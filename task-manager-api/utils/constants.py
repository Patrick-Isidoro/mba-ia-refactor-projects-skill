TASK_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
DONE_STATUS = 'done'
CLOSED_STATUSES = (DONE_STATUS, 'cancelled')
DEFAULT_STATUS = 'pending'

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_THRESHOLD = 2  # prioridades 1 e 2 contam como "alta"
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200

ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
ADMIN_ROLE = 'admin'
MIN_PASSWORD_LENGTH = 4

DEFAULT_COLOR = '#000000'
RECENT_ACTIVITY_DAYS = 7

DATE_FORMAT = '%Y-%m-%d'
EMAIL_PATTERN = r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$'
COLOR_PATTERN = r'^#[0-9a-fA-F]{6}$'
