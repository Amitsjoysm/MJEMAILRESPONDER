"""OTP Service - Email verification via 6-digit OTP"""
import random
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)

OTP_EXPIRY_MINUTES = 10


class OTPService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db

    def _generate_otp(self) -> str:
        return str(random.randint(100000, 999999))

    async def create_and_send_otp(self, email: str, smtp_email: str, smtp_password: str) -> bool:
        """Generate OTP, store it, and send via email. Returns True on success."""
        otp = self._generate_otp()
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRY_MINUTES)).isoformat()

        # Upsert OTP record
        await self.db.otp_verifications.update_one(
            {"email": email},
            {"$set": {
                "email": email,
                "otp": otp,
                "expires_at": expires_at,
                "verified": False,
                "attempts": 0,
                "created_at": datetime.now(timezone.utc).isoformat()
            }},
            upsert=True
        )

        # Send email
        try:
            self._send_email(email, otp, smtp_email, smtp_password)
            logger.info(f"OTP sent to {email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send OTP email to {email}: {e}")
            raise

    def _send_email(self, to_email: str, otp: str, smtp_email: str, smtp_password: str):
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Your verification code: {otp}"
        msg["From"] = smtp_email
        msg["To"] = to_email

        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto;padding:24px;">
            <h2 style="color:#7c3aed;">Email Verification</h2>
            <p>Use the code below to verify your email address:</p>
            <div style="font-size:32px;font-weight:bold;letter-spacing:8px;text-align:center;
                        padding:16px;margin:24px 0;background:#f5f3ff;border-radius:8px;color:#7c3aed;">
                {otp}
            </div>
            <p style="color:#6b7280;font-size:14px;">This code expires in {OTP_EXPIRY_MINUTES} minutes. If you didn't request this, ignore this email.</p>
        </div>
        """
        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(smtp_email, smtp_password)
            server.sendmail(smtp_email, to_email, msg.as_string())

    async def verify_otp(self, email: str, otp: str) -> bool:
        """Verify OTP. Returns True if valid."""
        record = await self.db.otp_verifications.find_one({"email": email})
        if not record:
            return False

        # Check max attempts (5)
        if record.get("attempts", 0) >= 5:
            return False

        # Increment attempts
        await self.db.otp_verifications.update_one(
            {"email": email},
            {"$inc": {"attempts": 1}}
        )

        # Check expiry
        expires_at = datetime.fromisoformat(record["expires_at"])
        if datetime.now(timezone.utc) > expires_at:
            return False

        if record["otp"] != otp:
            return False

        # Mark verified
        await self.db.otp_verifications.update_one(
            {"email": email},
            {"$set": {"verified": True}}
        )
        return True
