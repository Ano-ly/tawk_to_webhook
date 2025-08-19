import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    FLASK_ENV = os.getenv("FLASK_ENV", "production")
    PORT = int(os.getenv("PORT", "5000"))

    # Tawk.to
    TAWK_WEBHOOK_SECRET = os.getenv("TAWK_WEBHOOK_SECRET", "")

    # Destination number for notifications (E.164 w/o '+')
    WA_DESTINATION_NUMBER = os.getenv("WA_DESTINATION_NUMBER", "").strip()

    # open-wa / Selenium
    OPENWA_CLIENT = os.getenv("OPENWA_CLIENT", "chrome")
    OPENWA_LICENSE_KEY = os.getenv("OPENWA_LICENSE_KEY", "").strip() or None
    SELENIUM_REMOTE_URL = os.getenv("SELENIUM_REMOTE_URL", "").strip() or None
    OPENWA_LOGIN_WAIT_SECS = int(os.getenv("OPENWA_LOGIN_WAIT_SECS", "2"))

settings = Settings()
