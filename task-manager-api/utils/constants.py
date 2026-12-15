"""Constantes de domínio usadas por models, validators e controllers."""

# Tasks
STATUS_PENDING = 'pending'
STATUS_IN_PROGRESS = 'in_progress'
STATUS_DONE = 'done'
STATUS_CANCELLED = 'cancelled'
TASK_STATUSES = (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)
CLOSED_TASK_STATUSES = (STATUS_DONE, STATUS_CANCELLED)
DEFAULT_TASK_STATUS = STATUS_PENDING

PRIORITY_MIN = 1
PRIORITY_MAX = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2  # prioridades 1 e 2 contam como "alta" no relatório por usuário
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200
TAG_SEPARATOR = ','
DATE_FORMAT = '%Y-%m-%d'

# Usuários
ROLE_USER = 'user'
ROLE_ADMIN = 'admin'
ROLE_MANAGER = 'manager'
ROLES = (ROLE_USER, ROLE_ADMIN, ROLE_MANAGER)
TASK_ASSIGNER_ROLES = (ROLE_ADMIN, ROLE_MANAGER)  # podem criar/editar tasks de outros usuários
MIN_PASSWORD_LENGTH = 8
EMAIL_PATTERN = r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$'

# Categorias
DEFAULT_CATEGORY_COLOR = '#000000'
COLOR_PATTERN = r'^#[0-9a-fA-F]{6}$'

# Relatórios
RECENT_ACTIVITY_DAYS = 7
