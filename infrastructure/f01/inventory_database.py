"""Sanitized F01 inventory: never selects password hashes or connection strings."""
import json
from pathlib import Path

from sqlalchemy import create_engine, text

from database import ROOT, PRIVATE, admin_url
from autosoc.database_policy import OWNER, ROLES, GRANTS, TABLES

def inventory():
    engine = create_engine(admin_url(), hide_parameters=True)
    queries = {
        "server": "SELECT version(),current_database(),current_user,session_user,current_setting('ssl') AS ssl,"
                  "current_setting('password_encryption') AS password_encryption,current_setting('search_path') AS search_path",
        "roles": "SELECT rolname,rolsuper,rolinherit,rolcreaterole,rolcreatedb,rolcanlogin,rolreplication,rolbypassrls "
                 "FROM pg_roles WHERE rolname LIKE 'autosoc_f01%' ORDER BY rolname",
        "memberships": "SELECT pg_get_userbyid(roleid) AS role,pg_get_userbyid(member) AS member,"
                       "admin_option,inherit_option,set_option FROM pg_auth_members "
                       "WHERE pg_get_userbyid(member) LIKE 'autosoc_f01%'",
        "database": "SELECT datname,pg_get_userbyid(datdba) AS owner,datacl FROM pg_database WHERE datname=current_database()",
        "schemas": "SELECT nspname,pg_get_userbyid(nspowner) AS owner,nspacl FROM pg_namespace WHERE nspname='public'",
        "objects": "SELECT c.relname,c.relkind,pg_get_userbyid(c.relowner) AS owner,c.relacl FROM pg_class c "
                   "JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' ORDER BY c.relname",
        "defaults": "SELECT defaclrole::regrole::text AS creator,defaclnamespace::regnamespace::text AS schema,"
                    "defaclobjtype,defaclacl FROM pg_default_acl",
        "routines": "SELECT p.proname,p.prokind,p.prosecdef,pg_get_userbyid(p.proowner) AS owner,p.proacl FROM pg_proc p "
                    "JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public'",
        "hba": "SELECT line_number,type,database,user_name,address,auth_method,error FROM pg_hba_file_rules ORDER BY line_number",
        "tls": "SELECT ssl,version,cipher FROM pg_stat_ssl WHERE pid=pg_backend_pid()",
        "audit_snapshot": "SELECT count(*) AS rows,md5(coalesce(string_agg(row_to_json(x)::text,'' ORDER BY id),'')) AS digest FROM audit_log x",
        "jobs_snapshot": "SELECT count(*) AS rows,md5(coalesce(string_agg(row_to_json(x)::text,'' ORDER BY id),'')) AS digest FROM durable_jobs x",
        "revision": "SELECT version_num FROM alembic_version",
    }
    result = {"policy_version":1, "expected":GRANTS, "audit_reader_connection":"shared API + RBAC"}
    with engine.connect() as conn:
        result["after"] = {name:[dict(row) for row in conn.execute(text(sql)).mappings()]
                           for name,sql in queries.items()}
        result["effective"] = {}
        for kind, role in ROLES.items():
            rights = {"database":dict(conn.execute(text(
                "SELECT has_database_privilege(:r,current_database(),'CONNECT') AS connect,"
                "has_database_privilege(:r,current_database(),'CREATE') AS create,"
                "has_database_privilege(:r,current_database(),'TEMP') AS temporary"),{"r":role}).mappings().one()),
                "tables":{}}
            for table in TABLES:
                if not conn.scalar(text("SELECT to_regclass(:t)"),{"t":"public."+table}):
                    continue
                table_rights = {}
                for privilege in ("SELECT","INSERT","UPDATE","DELETE","TRUNCATE","REFERENCES","TRIGGER","MAINTAIN"):
                    table_rights[privilege] = conn.scalar(text("SELECT has_table_privilege(:r,:t,:p)"),
                                                        {"r":role,"t":"public."+table,"p":privilege})
                columns = conn.scalars(text("SELECT column_name FROM information_schema.columns "
                                            "WHERE table_schema='public' AND table_name=:t ORDER BY ordinal_position"),
                                       {"t":table}).all()
                table_rights["update_columns"] = [column for column in columns if conn.scalar(
                    text("SELECT has_column_privilege(:r,:t,:c,'UPDATE')"),
                    {"r":role,"t":"public."+table,"c":column})]
                rights["tables"][table] = table_rights
            result["effective"][kind] = rights
    before=json.loads((PRIVATE/"a4-backup/before.json").read_text())
    result["before"] = before
    result["historical_audit_preserved"] = before["audit_snapshot"] == result["after"]["audit_snapshot"]
    result["existing_jobs_preserved"] = before["jobs_snapshot"] == result["after"]["jobs_snapshot"]
    assert result["historical_audit_preserved"] and result["existing_jobs_preserved"]
    assert all(row["auth_method"] != "trust" and row["error"] is None for row in result["after"]["hba"])
    result["secret_files"] = [{"name":kind+".url","mode":oct((PRIVATE/(kind+".url")).stat().st_mode & 0o777)}
                              for kind in ROLES]
    engine.dispose()
    return result

if __name__=="__main__":
    result=inventory()
    path=ROOT/"docs/phases/F01/evidence/F01-A4_PRIVILEGE_MATRIX.json"
    path.write_text(json.dumps(result,default=str,indent=2)+"\n",encoding="utf-8")
    print("Sanitized inventory saved; historical audit and pending jobs unchanged.")
