from uuid import uuid4

from autosoc.domain.access import Principal, Role, permitted


def test_scope_and_default_denial():
    organization = uuid4()
    admin = Principal(uuid4(), organization, True, Role.ADMINISTRATOR)
    assert permitted(admin, "cases:read", organization)
    assert not permitted(admin, "cases:read", uuid4())
    assert not permitted(admin, "containment:execute", organization)
    assert not permitted(
        Principal(uuid4(), organization, False, Role.ADMINISTRATOR),
        "cases:read",
        organization,
    )


def test_service_identity_does_not_inherit_administration():
    organization = uuid4()
    service = Principal(
        uuid4(), organization, True, service_permissions=frozenset({"events:ingest"})
    )
    assert permitted(service, "events:ingest", organization)
    assert not permitted(service, "users:manage", organization)


def test_role_separation():
    organization = uuid4()
    auditor = Principal(uuid4(), organization, True, Role.AUDITOR)
    executive = Principal(uuid4(), organization, True, Role.EXECUTIVE_VIEWER)
    assert permitted(auditor, "audit:read", organization)
    assert not permitted(executive, "audit:read", organization)
    assert not permitted(executive, "cases:read", organization)
