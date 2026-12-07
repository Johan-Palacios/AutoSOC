"""Real PostgreSQL tests; external principal fixtures are explicitly simulated."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from autosoc.domain.access import Role
from autosoc.persistence.identity_models import BootstrapState, RoleDefinition
from autosoc.persistence.models import AuditLog, Membership, Organization, User
from autosoc.security.internal import (
    LocalAccessDenied,
    bootstrap,
    disable_identity,
    provision_service,
    provision_user,
    resolve_human,
    resolve_service,
)
from autosoc.security.oidc import TokenIdentity
from test_postgres import (
    db as db,
    pytestmark as pytestmark,
)  # isolated schema and real PostgreSQL

HUMAN = TokenIdentity("https://issuer.test", "human-sub", "human", frozenset())
HUMANS = frozenset({"human"})
SERVICES = frozenset({"connector"})
SERVICE = TokenIdentity("https://issuer.test", "service-sub", "connector", frozenset())


def boot(session, org, identity=HUMAN, **changes):
    args = dict(
        approved_issuer=HUMAN.issuer,
        approved_subject=HUMAN.subject,
        human_clients=HUMANS,
        organization_id=org,
        organization_name="Initial",
        correlation=uuid4(),
    )
    args.update(changes)
    return bootstrap(session, identity, **args)


def test_bootstrap_persisted_replay_and_catalog(db):
    engine, _ = db
    org = uuid4()
    with Session(engine.bootstrap_engine) as session, session.begin():
        user_id = boot(session, org)
    with Session(engine.bootstrap_engine) as session, session.begin():
        assert boot(session, org) == user_id
        user = session.get(User, user_id)
        assert (user.issuer, user.subject, user.active) == (
            HUMAN.issuer,
            HUMAN.subject,
            True,
        )
        assert session.get(Organization, org).name == "Initial"
        assert session.get(Membership, (user_id, org)).role == str(Role.ADMINISTRATOR)
        assert session.scalar(select(func.count()).select_from(RoleDefinition)) == 7
        assert session.scalar(select(func.count()).select_from(BootstrapState)) == 1
    with Session(engine) as inspection:
        assert inspection.scalar(select(func.count()).select_from(AuditLog)) == 2


def test_bootstrap_concurrent(db):
    engine, _ = db
    org = uuid4()

    def run(_):
        with Session(engine.bootstrap_engine) as session, session.begin():
            return boot(session, org)

    with ThreadPoolExecutor(max_workers=4) as pool:
        users = list(pool.map(run, range(4)))
    assert len(set(users)) == 1
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(User)) == 1
        assert session.scalar(select(func.count()).select_from(Membership)) == 1


@pytest.mark.parametrize(
    "identity,changes",
    [
        (TokenIdentity(HUMAN.issuer, "attacker", "human", frozenset()), {}),
        (TokenIdentity(HUMAN.issuer, HUMAN.subject, "connector", frozenset()), {}),
        (HUMAN, {"approved_issuer": "https://another.test"}),
    ],
)
def test_bootstrap_unapproved(db, identity, changes):
    engine, _ = db
    with (
        pytest.raises(LocalAccessDenied),
        Session(engine.bootstrap_engine) as session,
        session.begin(),
    ):
        boot(session, uuid4(), identity, **changes)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(BootstrapState)) == 0


def test_bootstrap_cannot_replace_and_rolls_back(db):
    engine, _ = db
    org = uuid4()
    with (
        pytest.raises(RuntimeError),
        Session(engine.bootstrap_engine) as session,
        session.begin(),
    ):
        boot(session, org)
        session.flush()
        raise RuntimeError("transaction failure")
    with Session(engine) as session:
        assert session.get(Organization, org) is None
        assert session.scalar(select(func.count()).select_from(AuditLog)) == 0
    with Session(engine.bootstrap_engine) as session, session.begin():
        user_id = boot(session, org)
    for changes in (
        {"organization_id": uuid4()},
        {"organization_name": "Changed"},
        {"approved_subject": "another"},
    ):
        principal = (
            HUMAN
            if "approved_subject" not in changes
            else TokenIdentity(HUMAN.issuer, "another", "human", frozenset())
        )
        with (
            pytest.raises(LocalAccessDenied),
            Session(engine.bootstrap_engine) as session,
            session.begin(),
        ):
            boot(session, org, principal, **changes)
    with Session(engine) as session:
        assert session.get(BootstrapState, 1).user_id == user_id


def test_internal_mapping_uses_only_issuer_subject(db):
    engine, org = db
    with Session(engine.bootstrap_engine) as session, session.begin():
        user_id = provision_user(session, HUMAN, org, Role.SOC_ANALYST, HUMANS, uuid4())
    with Session(engine) as session:
        assert resolve_human(session, HUMAN.issuer, HUMAN.subject).id == user_id
        for issuer, subject in (
            (HUMAN.issuer, "same-email-other-subject"),
            ("https://another.test", HUMAN.subject),
        ):
            with pytest.raises(LocalAccessDenied):
                resolve_human(session, issuer, subject)
        # Emails/display names are never stored or matched, so changing them cannot rebind an account.


def test_service_registration_scope_and_disable(db):
    engine, org = db
    with Session(engine) as session:
        with pytest.raises(LocalAccessDenied):
            resolve_service(session, SERVICE, SERVICES)
    with Session(engine.bootstrap_engine) as session, session.begin():
        sid = provision_service(
            session, SERVICE, org, {"alerts:ingest"}, SERVICES, uuid4()
        )
    with Session(engine) as session:
        context = resolve_service(session, SERVICE, SERVICES)
        assert context.id == sid and context.organization_id == org
        assert (
            context.permissions == frozenset({"alerts:ingest"}) and context.role is None
        )
        with pytest.raises(LocalAccessDenied):
            resolve_human(session, SERVICE.issuer, SERVICE.subject)
        with pytest.raises(LocalAccessDenied):
            resolve_service(session, HUMAN, SERVICES)
        with pytest.raises(LocalAccessDenied):
            resolve_service(
                session,
                TokenIdentity(SERVICE.issuer, SERVICE.subject, "other", frozenset()),
                SERVICES,
            )
    with Session(engine.bootstrap_engine) as session, session.begin():
        disable_identity(session, sid, "service", uuid4())
    with Session(engine) as session:
        with pytest.raises(LocalAccessDenied):
            resolve_service(session, SERVICE, SERVICES)


@pytest.mark.parametrize(
    "permissions", [{"users:manage"}, {"roles:manage"}, {"settings:manage"}]
)
def test_service_no_administrative_registration(db, permissions):
    engine, org = db
    with (
        pytest.raises(LocalAccessDenied),
        Session(engine.bootstrap_engine) as session,
        session.begin(),
    ):
        provision_service(session, SERVICE, org, permissions, SERVICES, uuid4())


def test_service_cannot_change_scope_or_human_bootstrap(db):
    engine, org = db
    with Session(engine.bootstrap_engine) as session, session.begin():
        provision_service(session, SERVICE, org, set(), SERVICES, uuid4())
    with (
        pytest.raises(LocalAccessDenied),
        Session(engine.bootstrap_engine) as session,
        session.begin(),
    ):
        provision_service(session, SERVICE, uuid4(), set(), SERVICES, uuid4())
    with (
        pytest.raises(LocalAccessDenied),
        Session(engine.bootstrap_engine) as session,
        session.begin(),
    ):
        provision_user(session, SERVICE, org, Role.ADMINISTRATOR, HUMANS, uuid4())


def test_last_administrator_protected(db):
    engine, _ = db
    with Session(engine.bootstrap_engine) as session, session.begin():
        uid = boot(session, uuid4())
    with (
        pytest.raises(LocalAccessDenied, match="last_administrator"),
        Session(engine.bootstrap_engine) as session,
        session.begin(),
    ):
        disable_identity(session, uid, "human", uuid4())
