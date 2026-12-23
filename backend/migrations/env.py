"""Run through `python -m refundry.manage setup`, which supplies the connection and role name."""

from alembic import context

from refundry.core.database import Base
from refundry.modules.audit import models as _audit  # noqa: F401 - registers its tables
from refundry.modules.auth import models as _auth  # noqa: F401
from refundry.modules.cases import models as _cases  # noqa: F401
from refundry.modules.payments import models as _payments  # noqa: F401

context.configure(connection=context.config.attributes["connection"], target_metadata=Base.metadata)
with context.begin_transaction():
    context.run_migrations()
