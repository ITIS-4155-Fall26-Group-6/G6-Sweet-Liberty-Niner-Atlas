
import os
import logging
from pathlib import Path
from html import escape
from infisical_sdk import InfisicalSDKClient
from dotenv import load_dotenv, set_key
from fastapi_mail import (
    FastMail,
    MessageSchema,
    ConnectionConfig,
    MessageType
)

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH)

required_vars = [
    "MAIL_USERNAME",
    "MAIL_PASSWORD",
    "MAIL_FROM",
    "INFISICAL_CLIENT_ID",
    "INFISICAL_CLIENT_SECRET",
    "INFISICAL_PROJECT_ID",
    "INFISICAL_ENVIRONMENT"
]

logger = logging.getLogger(__name__)

def var_checker():
    for var in required_vars:
        if not os.getenv(var):
            set_key(ENV_PATH, var, "")


# Retrieve mail info from Infisical, we do this so the password to access the Niner Atlas gmail isnt hardcoded 
# Since, it would not be possible for the information to be created into the .env file without it being hardcoded
def Retrieve_Email_Credentials():
    
    if os.getenv("MAIL_USERNAME") and os.getenv("MAIL_PASSWORD"):
        logger.info("Mail Parameters are already populated")
        return
    
    client = InfisicalSDKClient(host="https://app.infisical.com")
    client.auth.universal_auth.login(
        os.environ.get("INFISICAL_CLIENT_ID"),
        os.environ.get("INFISICAL_CLIENT_SECRET")
    )
    
    E_usr = client.secrets.get_secret_by_name(
        secret_name="MAIL_USERNAME",
        project_id=os.environ.get("INFISICAL_PROJECT_ID"),
        environment_slug=os.environ.get("INFISICAL_ENVIRONMENT"),
        secret_path="/"
    )
    
    E_pass = client.secrets.get_secret_by_name(
        secret_name="MAIL_PASSWORD",
        project_id=os.environ.get("INFISICAL_PROJECT_ID"),
        environment_slug=os.environ.get("INFISICAL_ENVIRONMENT"),
        secret_path="/"
    )
    
    E_from = client.secrets.get_secret_by_name(
        secret_name="MAIL_FROM",
        project_id=os.environ.get("INFISICAL_PROJECT_ID"),
        environment_slug=os.environ.get("INFISICAL_ENVIRONMENT"),
        secret_path="/"
    )
    
    if not E_usr.secretValue or not E_pass.secretValue or not E_from.secretValue:
        raise RuntimeError (
            f"Unable to grab Email Credentials from Infisical"
        )
        
    
    set_key(ENV_PATH, "MAIL_USERNAME", E_usr.secretValue)
    set_key(ENV_PATH, "MAIL_PASSWORD", E_pass.secretValue)
    set_key(ENV_PATH, "MAIL_FROM", E_from.secretValue)
    return
    
        
        
var_checker()
Retrieve_Email_Credentials()
load_dotenv(ENV_PATH, override=True)

# Mailtrap SMTP configuration.
conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_FROM_NAME="Niner Atlas",
    MAIL_PORT=587,
    MAIL_SERVER="smtp.gmail.com",
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)


async def sendEmail(user, events):

    event_html = ""

    # Generate HTML for every upcoming event.
    for event in events:

        start_time = event.start_time.strftime(
            "%B %d, %Y at %I:%M %p"
        )

        end_time = (
            event.end_time.strftime("%I:%M %p")
            if event.end_time else "Not specified"
        )

        event_html += f"""
            <div style="
                padding: 15px;
                margin-bottom: 15px;
                border: 1px solid #ddd;
                border-radius: 8px;
            ">

                <h3>{escape(event.name or "Untitled Event")}</h3>

                <p><strong>Date:</strong> {escape(start_time)}</p>

                <p><strong>End Time:</strong> {escape(end_time)}</p>

                <p><strong>Location:</strong>
                    {escape(event.place or "Not specified")}
                </p>

                <p><strong>Type:</strong>
                    {escape(event.type or "Not specified")}
                </p>

                <p><strong>Description:</strong>
                    {escape(event.info or "No description")}
                </p>

            </div>
        """

    if not events:
        event_html = """
            <p>You currently have no upcoming calendar events.</p>
        """

    # Personalized email template.
    template = f"""
        <html>
        <body style="font-family: Arial, sans-serif;">

            <h2>Hello, {escape(user.username)}!</h2>

            <p>Here are your upcoming events from Niner Atlas.</p>

            <hr>

            <h3>Your Upcoming Calendar Events</h3>

            {event_html}

            <hr>

            <p>Thank you for using Niner Atlas!</p>

        </body>
        </html>
    """

    message = MessageSchema(
        subject="Your Upcoming Niner Atlas Events",
        recipients=[user.email],
        body=template,
        subtype=MessageType.html
    )

    fm = FastMail(conf)

    try:
        await fm.send_message(message)

        logger.info(
            "Test email sent for user %s",
            user.username
        )

    except Exception:
        logger.exception("Failed to send Niner Atlas email")
        raise
