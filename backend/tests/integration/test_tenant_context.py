"""Every transaction of a unit of work carries the tenant from its caller (rule 2, ADR-0003)."""

import uuid

from sqlalchemy import Engine, text

from lip.platform.db import current_tenant, unit_of_work

SETTING = text("SELECT current_setting('app.tenant_id', true)")


def test_unit_of_work_sets_tenant_on_every_transaction(engine: Engine) -> None:
    tenant = uuid.uuid4()
    with unit_of_work(tenant, engine=engine) as session:
        assert current_tenant(session) == tenant
        assert session.execute(SETTING).scalar_one() == str(tenant)
        session.commit()  # a new transaction starts on the next query
        assert session.execute(SETTING).scalar_one() == str(tenant)


def test_public_unit_of_work_has_no_tenant(engine: Engine) -> None:
    with unit_of_work(None, engine=engine) as session:
        assert session.execute(SETTING).scalar_one() in ("", None)


def test_tenant_setting_does_not_leak_to_the_next_unit_of_work(engine: Engine) -> None:
    with unit_of_work(uuid.uuid4(), engine=engine) as session:
        session.execute(SETTING)
    with unit_of_work(None, engine=engine) as session:  # likely reuses the same pooled connection
        assert session.execute(SETTING).scalar_one() in ("", None)
