import asyncio
import os

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.tenant import Tenant, TenantMembership


async def main() -> None:
    tenant_id = os.environ["BOOTSTRAP_TENANT_ID"].strip()
    tenant_name = os.environ["BOOTSTRAP_TENANT_NAME"].strip()
    owner_subject = os.environ["BOOTSTRAP_OWNER_SUBJECT"].strip()

    if not tenant_id or not tenant_name or not owner_subject:
        raise ValueError("Bootstrap tenant and owner values must be non-empty")

    async with SessionLocal() as session:
        tenant = await session.get(Tenant, tenant_id)
        if tenant is None:
            tenant = Tenant(id=tenant_id, name=tenant_name, status="active")
            session.add(tenant)
            await session.flush()

        membership = await session.scalar(
            select(TenantMembership).where(
                TenantMembership.tenant_id == tenant_id,
                TenantMembership.user_id == owner_subject,
            )
        )
        if membership is None:
            session.add(
                TenantMembership(
                    tenant_id=tenant_id,
                    user_id=owner_subject,
                    role="tenant_owner",
                    status="active",
                )
            )
        else:
            membership.role = "tenant_owner"
            membership.status = "active"

        await session.commit()
        print(f"Tenant {tenant_id} and owner membership are ready.")


if __name__ == "__main__":
    asyncio.run(main())
