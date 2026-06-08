"""make_lord_id_autoincrement

Revision ID: ee42d097d170
Revises: 87bfe40fb665
Create Date: 2025-03-31 11:53:25.831169

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ee42d097d170'
down_revision: Union[str, None] = '87bfe40fb665'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.drop_constraint('castle_ibfk_2', 'castle', type_='foreignkey')
    op.alter_column('lord', 'id', existing_type=sa.Integer, autoincrement=True)
    op.create_foreign_key('castle_ibfk_2', 'castle', 'lord', ['lord_id'], ['id'])

def downgrade():
    op.drop_constraint('castle_ibfk_2', 'castle', type_='foreignkey')
    op.alter_column('lord', 'id', existing_type=sa.Integer, autoincrement=False)
    op.create_foreign_key('castle_ibfk_2', 'castle', 'lord', ['lord_id'], ['id'])