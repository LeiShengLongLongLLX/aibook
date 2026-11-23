from datetime import time

OPEN_TIME = time(8, 0)
CLOSE_TIME = time(21, 0)
MAX_ADVANCE_DAYS = 14
MIN_DURATION_MINUTES = 30
MAX_DURATION_MINUTES = 240
STEP_MINUTES = 30
BUFFER_MINUTES = 10
MIN_NOTICE_MINUTES = 30
MAX_CLARIFY_ROUNDS = 3
TZ_NAME = "Asia/Shanghai"

REQUIRED_SLOTS = ("date", "start_time", "duration_min", "people")
