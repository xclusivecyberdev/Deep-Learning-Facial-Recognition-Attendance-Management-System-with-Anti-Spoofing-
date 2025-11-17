"""
Attendance Management Service
Handles attendance logging, verification, and reporting
"""
import numpy as np
from typing import List, Optional, Dict, Tuple
from datetime import datetime, date, time, timedelta
from loguru import logger

from backend.models.database import AttendanceStatus


class AttendanceService:
    """
    Manages attendance logging and verification
    """

    def __init__(
        self,
        grace_period_minutes: int = 15,
        early_leave_threshold_minutes: int = 30,
    ):
        """
        Initialize attendance service

        Args:
            grace_period_minutes: Grace period for late arrival
            early_leave_threshold_minutes: Threshold for early leave detection
        """
        self.grace_period = grace_period_minutes
        self.early_leave_threshold = early_leave_threshold_minutes

        logger.info(
            f"Attendance service initialized (grace={grace_period_minutes}min, "
            f"early_leave={early_leave_threshold_minutes}min)"
        )

    async def log_attendance(
        self,
        user_id: int,
        camera_id: int,
        detection_data: Dict,
        work_schedule: Optional[Dict] = None,
    ) -> Dict:
        """
        Log attendance entry

        Args:
            user_id: User ID
            camera_id: Camera ID
            detection_data: Detection result data
            work_schedule: Work schedule configuration

        Returns:
            Attendance log data
        """
        try:
            now = datetime.utcnow()
            today = now.date().isoformat()

            # Determine attendance status
            status = self._determine_status(now, work_schedule)

            # Prepare log entry
            log_entry = {
                "user_id": user_id,
                "camera_id": camera_id,
                "timestamp": now.isoformat(),
                "date": today,
                "status": status,
                "confidence": detection_data.get("recognition_score", 0.0),
                "is_live": detection_data.get("is_live", False),
                "liveness_score": detection_data.get("liveness_score", 0.0),
                "location": detection_data.get("location"),
                "latitude": detection_data.get("latitude"),
                "longitude": detection_data.get("longitude"),
                "snapshot_path": detection_data.get("snapshot_path"),
                "metadata": {
                    "detection_confidence": detection_data.get("confidence", 0.0),
                    "liveness_details": detection_data.get("liveness_details", {}),
                    "bbox": detection_data.get("bbox"),
                },
            }

            logger.info(
                f"Attendance logged: user_id={user_id}, camera_id={camera_id}, "
                f"status={status}"
            )

            # In production, save to database here
            # await db.attendance_logs.insert_one(log_entry)

            return log_entry

        except Exception as e:
            logger.error(f"Attendance logging error: {e}")
            raise

    def _determine_status(
        self, timestamp: datetime, work_schedule: Optional[Dict] = None
    ) -> str:
        """
        Determine attendance status based on timestamp and schedule

        Args:
            timestamp: Attendance timestamp
            work_schedule: Work schedule (start_time, end_time)

        Returns:
            Attendance status
        """
        if work_schedule is None:
            return AttendanceStatus.PRESENT

        try:
            # Parse work times
            work_start = datetime.strptime(
                work_schedule.get("work_start_time", "09:00"), "%H:%M"
            ).time()
            work_end = datetime.strptime(
                work_schedule.get("work_end_time", "17:00"), "%H:%M"
            ).time()

            current_time = timestamp.time()

            # Check if it's a check-in (morning) or check-out (evening)
            midday = time(12, 0)

            if current_time < midday:
                # Morning check-in
                grace_time = (
                    datetime.combine(date.today(), work_start)
                    + timedelta(minutes=self.grace_period)
                ).time()

                if current_time <= grace_time:
                    return AttendanceStatus.PRESENT
                else:
                    return AttendanceStatus.LATE
            else:
                # Evening check-out
                early_time = (
                    datetime.combine(date.today(), work_end)
                    - timedelta(minutes=self.early_leave_threshold)
                ).time()

                if current_time >= work_end:
                    return AttendanceStatus.PRESENT
                elif current_time <= early_time:
                    return AttendanceStatus.EARLY_LEAVE
                else:
                    return AttendanceStatus.PRESENT

        except Exception as e:
            logger.error(f"Status determination error: {e}")
            return AttendanceStatus.PRESENT

    async def get_daily_attendance(
        self, date_str: str, department: Optional[str] = None
    ) -> List[Dict]:
        """
        Get daily attendance records

        Args:
            date_str: Date string (YYYY-MM-DD)
            department: Optional department filter

        Returns:
            List of attendance records
        """
        try:
            logger.info(f"Fetching attendance for date={date_str}, dept={department}")

            # In production, query database
            # query = {"date": date_str}
            # if department:
            #     query["user.department"] = department
            #
            # records = await db.attendance_logs.find(query).to_list(length=None)

            # Mock data for demonstration
            records = []

            return records

        except Exception as e:
            logger.error(f"Error fetching daily attendance: {e}")
            raise

    async def get_user_attendance_history(
        self,
        user_id: int,
        start_date: str,
        end_date: str,
    ) -> List[Dict]:
        """
        Get attendance history for a user

        Args:
            user_id: User ID
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of attendance records
        """
        try:
            logger.info(
                f"Fetching attendance history: user_id={user_id}, "
                f"period={start_date} to {end_date}"
            )

            # In production, query database with date range
            records = []

            return records

        except Exception as e:
            logger.error(f"Error fetching attendance history: {e}")
            raise

    async def calculate_attendance_stats(
        self, user_id: int, month: int, year: int
    ) -> Dict:
        """
        Calculate attendance statistics for a user

        Args:
            user_id: User ID
            month: Month (1-12)
            year: Year

        Returns:
            Statistics dictionary
        """
        try:
            # In production, aggregate from database
            stats = {
                "user_id": user_id,
                "month": month,
                "year": year,
                "total_days": 0,
                "present_days": 0,
                "absent_days": 0,
                "late_days": 0,
                "early_leave_days": 0,
                "attendance_rate": 0.0,
                "average_check_in_time": None,
                "average_check_out_time": None,
            }

            logger.info(f"Calculated attendance stats for user_id={user_id}")

            return stats

        except Exception as e:
            logger.error(f"Error calculating stats: {e}")
            raise

    async def mark_absent(self, user_id: int, date_str: str, reason: str = "") -> Dict:
        """
        Mark a user as absent for a specific date

        Args:
            user_id: User ID
            date_str: Date (YYYY-MM-DD)
            reason: Absence reason

        Returns:
            Absence record
        """
        try:
            absence = {
                "user_id": user_id,
                "date": date_str,
                "status": AttendanceStatus.ABSENT,
                "reason": reason,
                "marked_at": datetime.utcnow().isoformat(),
            }

            logger.info(f"Marked absent: user_id={user_id}, date={date_str}")

            # In production, save to database

            return absence

        except Exception as e:
            logger.error(f"Error marking absent: {e}")
            raise


class AlertManager:
    """
    Manages security alerts and notifications
    """

    def __init__(self):
        logger.info("Alert manager initialized")

    async def create_alert(
        self,
        alert_type: str,
        severity: str,
        title: str,
        message: str,
        camera_id: Optional[int] = None,
        metadata: Optional[Dict] = None,
    ) -> Dict:
        """
        Create a new alert

        Args:
            alert_type: Type of alert
            severity: Severity level (low, medium, high, critical)
            title: Alert title
            message: Alert message
            camera_id: Associated camera ID
            metadata: Additional metadata

        Returns:
            Alert data
        """
        try:
            alert = {
                "type": alert_type,
                "severity": severity,
                "title": title,
                "message": message,
                "camera_id": camera_id,
                "is_read": False,
                "is_resolved": False,
                "metadata": metadata or {},
                "created_at": datetime.utcnow().isoformat(),
            }

            logger.warning(
                f"Alert created: [{severity}] {alert_type} - {title} "
                f"(camera_id={camera_id})"
            )

            # In production, save to database and send notifications
            # await db.alerts.insert_one(alert)
            # await self.send_notifications(alert)

            return alert

        except Exception as e:
            logger.error(f"Error creating alert: {e}")
            raise

    async def alert_unknown_person(
        self, camera_id: int, detection_data: Dict, snapshot_path: Optional[str] = None
    ) -> Dict:
        """Create alert for unknown person detection"""
        return await self.create_alert(
            alert_type="unknown_person",
            severity="medium",
            title="Unknown Person Detected",
            message=f"An unrecognized individual was detected at camera {camera_id}",
            camera_id=camera_id,
            metadata={
                "detection_confidence": detection_data.get("confidence"),
                "location": detection_data.get("location"),
                "snapshot_path": snapshot_path,
            },
        )

    async def alert_spoofing_attempt(
        self, camera_id: int, detection_data: Dict, snapshot_path: Optional[str] = None
    ) -> Dict:
        """Create alert for spoofing attempt"""
        return await self.create_alert(
            alert_type="spoofing_attempt",
            severity="high",
            title="Spoofing Attempt Detected",
            message=f"A potential spoofing attack was detected at camera {camera_id}",
            camera_id=camera_id,
            metadata={
                "liveness_score": detection_data.get("liveness_score"),
                "liveness_details": detection_data.get("liveness_details"),
                "snapshot_path": snapshot_path,
            },
        )

    async def alert_camera_offline(self, camera_id: int, camera_name: str) -> Dict:
        """Create alert for offline camera"""
        return await self.create_alert(
            alert_type="camera_offline",
            severity="high",
            title="Camera Offline",
            message=f"Camera '{camera_name}' (ID: {camera_id}) has gone offline",
            camera_id=camera_id,
        )

    async def send_notifications(self, alert: Dict):
        """
        Send notifications for an alert

        Args:
            alert: Alert data
        """
        # In production, implement email, SMS, Telegram, etc.
        logger.info(f"Sending notifications for alert: {alert.get('title')}")
        pass
