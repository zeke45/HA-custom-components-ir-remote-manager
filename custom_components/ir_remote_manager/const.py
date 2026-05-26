"""Constants for IR Remote Manager."""

DOMAIN = "ir_remote_manager"
PLATFORMS = ["sensor", "select", "text", "switch"]

DEFAULT_STATUS = "Prêt."

# ── State keys (in-memory coordinator state) ──────────────────────────────────
STATE_LEARNING_ACTIVE = "learning_active"
STATE_CODE_READY = "code_ready"
STATE_STATUS = "status"
STATE_LEARNED_CODE = "learned_code"
STATE_SELECTED_REMOTE = "selected_remote"
STATE_SELECTED_BUTTON = "selected_button"
STATE_SEND_REMOTE = "send_selected_remote"
STATE_SEND_BUTTON = "send_selected_button"
STATE_LEARN_DEVICE = "learn_device"
STATE_SEND_DEVICE = "send_device"
STATE_DELETE_DEVICE = "delete_device"
STATE_NEW_REMOTE_NAME = "new_remote_name"
STATE_NEW_BUTTON_NAME = "new_button_name"
STATE_NEW_ZIGBEE_LABEL = "new_zigbee_label"
STATE_NEW_ZIGBEE_ID = "new_zigbee_id"

