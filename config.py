"""
LumaSense Configuration
All tunable parameters for the system
"""

# ===== TIMING PARAMETERS =====
VACANCY_TIMER_CORRIDOR = 60      # seconds - short timer for hallways
VACANCY_TIMER_KITCHEN = 180      # seconds - medium timer
VACANCY_TIMER_LIVING = 300       # seconds - long timer for living spaces
VACANCY_TIMER_OFFICE = 240       # seconds - office/work areas

HOLD_TIMEOUT = 30                # seconds - how long to keep light on after last movement
OVERRIDE_TIMEOUT = 1800          # seconds - 30 minutes auto-clear for manual override

# ===== DAYLIGHT CONTROL PARAMETERS =====
TARGET_LUX_DAY = 300.0           # lux - bright daytime target
TARGET_LUX_EVENING = 180.0       # lux - comfortable evening target
TARGET_LUX_NIGHT = 80.0          # lux - gentle night lighting

MIN_BRIGHTNESS_DAY = 20          # % - minimum brightness during day
MIN_BRIGHTNESS_EVENING = 15      # % - minimum brightness during evening
MIN_BRIGHTNESS_NIGHT = 10        # % - minimum brightness at night

HYSTERESIS = 30.0                # lux - deadband to prevent oscillation
RATE_LIMIT = 5.0                 # %/second - max brightness change rate

# ===== SENSOR PARAMETERS =====
MMWAVE_MAX_DISTANCE = 6.0        # meters - maximum detection distance
MMWAVE_SENSITIVITY = 60          # % - detection sensitivity

PIR_COOLDOWN = 3                 # seconds - minimum time between PIR triggers

# ===== SCENE SCHEDULE =====
# Format: (start_hour, scene_name)
SCENE_SCHEDULE = [
    (0, 'night'),
    (7, 'day'),
    (19, 'evening'),
    (23, 'night')
]

# ===== SYSTEM PARAMETERS =====
CONTROL_LOOP_RATE = 10           # Hz - how often to update control
SENSOR_READ_RATE = 100           # Hz - how often to read sensors
FADE_TIME_ON = 0.3               # seconds - fade in time
FADE_TIME_OFF = 0.8              # seconds - fade out time

# ===== FAIL-SAFE PARAMETERS =====
SENSOR_TIMEOUT = 5               # seconds - declare sensor failed if no reading
DEFAULT_BRIGHTNESS_ON_FAULT = 50 # % - safe brightness if sensors fail
WATCHDOG_TIMEOUT = 8             # seconds - system restart if frozen

# ===== LOGGING =====
LOG_EVENTS = True                # Enable event logging
LOG_FILE = "lumasense_log.txt"   # Log file name
DEBUG_MODE = True                # Enable debug prints

# ===== ROOM PROFILES =====
# Predefined profiles for different room types
ROOM_PROFILES = {
    'office': {
        'vacancy_timer': VACANCY_TIMER_OFFICE,
        'target_lux': TARGET_LUX_DAY,
        'min_brightness': MIN_BRIGHTNESS_DAY
    },
    'living_room': {
        'vacancy_timer': VACANCY_TIMER_LIVING,
        'target_lux': TARGET_LUX_EVENING,
        'min_brightness': MIN_BRIGHTNESS_EVENING
    },
    'corridor': {
        'vacancy_timer': VACANCY_TIMER_CORRIDOR,
        'target_lux': TARGET_LUX_DAY,
        'min_brightness': MIN_BRIGHTNESS_DAY
    },
    'kitchen': {
        'vacancy_timer': VACANCY_TIMER_KITCHEN,
        'target_lux': TARGET_LUX_DAY,
        'min_brightness': MIN_BRIGHTNESS_DAY
    }
}
