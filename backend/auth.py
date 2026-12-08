import jwt
import os
import secrets
import csv
from dotenv import load_dotenv
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta, timezone

load_dotenv()
security = HTTPBearer()
# key = os.environ.get('KEY')  # Key is in your .env file

def key_handler():
    current_key = os.environ.get('KEY')
    if current_key:
        return current_key
    
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            for line in f:
                if line.strip().startswith('KEY='):
                    extracted_key = line.strip().split('KEY=', 1)[1]
                    os.environ['KEY'] = extracted_key
                    return extracted_key
    
    secret_key = secrets.token_hex(32)
    env_line = f"\nKEY={secret_key}\n"
    
    try:
        with open('.env', 'a') as f:
            f.write(env_line)

        os.environ['KEY'] = secret_key
        return secret_key
    except (IOError, OSError) as error:
        print("Unable to create key")
        return None

class tokenBlacklist:
    def __init__(self, filepath=None):
        self.filepath = filepath or os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "token_blacklist.csv"
        )
        if not os.path.exists(self.filepath):
            with open(self.filepath, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["token", "expires_at"])
                
    def add(self, token: str, payload: dict):
        expires_at = payload.get("exp")

        if not isinstance(expires_at, (int, float)):
            raise HTTPException(status_code=400, detail="Invalid token expiration")
            
        self.cleanup()

        with open(self.filepath, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([token, expires_at])
        return {"message": "Token has been blacklisted"}

    def validate(self, token: str) -> bool:
        now = datetime.now(timezone.utc).timestamp()

        with open(self.filepath, "r", newline="") as f:
            reader = csv.reader(f)
            next(reader, None)

            for row in reader:
                if len(row) < 2:
                    continue

                stored_token, expires_at = row[0], row[1]

                try:
                    expires_at = float(expires_at)
                except ValueError:
                    continue

            # Only reject tokens that are actively blacklisted.
                if stored_token == token and expires_at > now:
                    return False

        return True

    def cleanup(self):
        now = datetime.now(timezone.utc).timestamp()
        valid_entries = []

        with open(self.filepath, "r", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)

            for row in reader:
                if len(row) < 2:
                    continue

                try:
                    if float(row[1]) > now:
                        valid_entries.append(row)
                except ValueError:
                    continue

        with open(self.filepath, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["token", "expires_at"])
            writer.writerows(valid_entries)

blacklist = tokenBlacklist()

def create_token(payload):
    token_payload = {
        **payload,
        'exp': datetime.now(timezone.utc) + timedelta(hours=1)
    }
    key = key_handler()
    if key:
        return jwt.encode(token_payload, key, algorithm='HS256')
    else:
        return None


def validate_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    key = key_handler()
    try:
        payload = jwt.decode(token,key,algorithms=['HS256'])
        # Check if token has been revoked.
        if not blacklist.validate(token):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked"
            )
        return payload

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
