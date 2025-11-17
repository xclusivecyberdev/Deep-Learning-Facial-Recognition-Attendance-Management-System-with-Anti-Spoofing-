"""
Reporting Service
Generates PDF and CSV reports for attendance data
"""
import pandas as pd
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
import io
from loguru import logger


class ReportGenerator:
    """
    Generates attendance reports in various formats
    """

    def __init__(self, output_dir: str = "./data/reports"):
        """
        Initialize report generator

        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Report generator initialized (output_dir={output_dir})")

    async def generate_daily_report(
        self, date: str, attendance_data: List[Dict], format: str = "pdf"
    ) -> str:
        """
        Generate daily attendance report

        Args:
            date: Date string (YYYY-MM-DD)
            attendance_data: List of attendance records
            format: Output format ('pdf' or 'csv')

        Returns:
            Path to generated report
        """
        try:
            if format.lower() == "pdf":
                return await self._generate_daily_pdf(date, attendance_data)
            elif format.lower() == "csv":
                return await self._generate_daily_csv(date, attendance_data)
            else:
                raise ValueError(f"Unsupported format: {format}")

        except Exception as e:
            logger.error(f"Error generating daily report: {e}")
            raise

    async def _generate_daily_pdf(
        self, date: str, attendance_data: List[Dict]
    ) -> str:
        """Generate daily report as PDF"""
        filename = f"daily_report_{date}.pdf"
        filepath = self.output_dir / filename

        # Create PDF document
        doc = SimpleDocTemplate(str(filepath), pagesize=A4)
        story = []
        styles = getSampleStyleSheet()

        # Title
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontSize=24,
            textColor=colors.HexColor("#1f2937"),
            spaceAfter=30,
            alignment=1,  # Center
        )

        title = Paragraph(f"Daily Attendance Report<br/>{date}", title_style)
        story.append(title)
        story.append(Spacer(1, 0.2 * inch))

        # Summary statistics
        total = len(attendance_data)
        present = sum(1 for r in attendance_data if r.get("status") == "present")
        late = sum(1 for r in attendance_data if r.get("status") == "late")
        absent = sum(1 for r in attendance_data if r.get("status") == "absent")

        summary_data = [
            ["Metric", "Count", "Percentage"],
            ["Total Employees", str(total), "100%"],
            ["Present", str(present), f"{(present/total*100):.1f}%"],
            ["Late", str(late), f"{(late/total*100):.1f}%"],
            ["Absent", str(absent), f"{(absent/total*100):.1f}%"],
        ]

        summary_table = Table(summary_data, colWidths=[2 * inch, 1.5 * inch, 1.5 * inch])
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 12),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ]
            )
        )

        story.append(summary_table)
        story.append(Spacer(1, 0.3 * inch))

        # Detailed attendance table
        story.append(Paragraph("Detailed Attendance Log", styles["Heading2"]))
        story.append(Spacer(1, 0.2 * inch))

        # Prepare attendance data for table
        attendance_table_data = [
            ["Employee ID", "Name", "Department", "Check-in", "Status"]
        ]

        for record in attendance_data:
            attendance_table_data.append(
                [
                    record.get("employee_id", "N/A"),
                    record.get("name", "Unknown"),
                    record.get("department", "N/A"),
                    record.get("timestamp", "N/A"),
                    record.get("status", "N/A").upper(),
                ]
            )

        attendance_table = Table(
            attendance_table_data,
            colWidths=[1.2 * inch, 1.8 * inch, 1.5 * inch, 1.3 * inch, 1 * inch],
        )

        attendance_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
                ]
            )
        )

        story.append(attendance_table)

        # Footer
        story.append(Spacer(1, 0.5 * inch))
        footer_text = f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        story.append(Paragraph(footer_text, styles["Normal"]))

        # Build PDF
        doc.build(story)

        logger.info(f"Daily PDF report generated: {filepath}")
        return str(filepath)

    async def _generate_daily_csv(
        self, date: str, attendance_data: List[Dict]
    ) -> str:
        """Generate daily report as CSV"""
        filename = f"daily_report_{date}.csv"
        filepath = self.output_dir / filename

        # Convert to DataFrame
        df = pd.DataFrame(attendance_data)

        # Select and order columns
        columns = [
            "employee_id",
            "name",
            "department",
            "timestamp",
            "status",
            "confidence",
            "liveness_score",
            "location",
        ]

        # Keep only existing columns
        existing_columns = [col for col in columns if col in df.columns]
        df = df[existing_columns]

        # Save to CSV
        df.to_csv(filepath, index=False)

        logger.info(f"Daily CSV report generated: {filepath}")
        return str(filepath)

    async def generate_monthly_report(
        self,
        month: int,
        year: int,
        department: Optional[str] = None,
        format: str = "pdf",
    ) -> str:
        """
        Generate monthly attendance report

        Args:
            month: Month (1-12)
            year: Year
            department: Optional department filter
            format: Output format ('pdf' or 'csv')

        Returns:
            Path to generated report
        """
        try:
            logger.info(
                f"Generating monthly report: {year}-{month:02d}, dept={department}"
            )

            # In production, fetch data from database
            # For now, create placeholder
            filename = f"monthly_report_{year}_{month:02d}"
            if department:
                filename += f"_{department}"
            filename += f".{format}"

            filepath = self.output_dir / filename

            # Create report (simplified)
            if format.lower() == "pdf":
                # Create PDF report
                doc = SimpleDocTemplate(str(filepath), pagesize=A4)
                story = []
                styles = getSampleStyleSheet()

                title = Paragraph(
                    f"Monthly Attendance Report<br/>{year}-{month:02d}",
                    styles["Title"],
                )
                story.append(title)

                doc.build(story)
            else:
                # Create CSV report
                df = pd.DataFrame(
                    {
                        "Note": [
                            "This is a placeholder monthly report. Implement data fetching in production."
                        ]
                    }
                )
                df.to_csv(filepath, index=False)

            logger.info(f"Monthly report generated: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating monthly report: {e}")
            raise

    async def generate_user_report(
        self, user_id: int, start_date: str, end_date: str, format: str = "pdf"
    ) -> str:
        """
        Generate individual user attendance report

        Args:
            user_id: User ID
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            format: Output format

        Returns:
            Path to generated report
        """
        try:
            logger.info(
                f"Generating user report: user_id={user_id}, "
                f"period={start_date} to {end_date}"
            )

            filename = f"user_report_{user_id}_{start_date}_to_{end_date}.{format}"
            filepath = self.output_dir / filename

            # In production, fetch user data and generate report
            # Placeholder implementation
            if format.lower() == "pdf":
                doc = SimpleDocTemplate(str(filepath), pagesize=A4)
                story = []
                styles = getSampleStyleSheet()

                title = Paragraph(
                    f"User Attendance Report<br/>User ID: {user_id}<br/>"
                    f"{start_date} to {end_date}",
                    styles["Title"],
                )
                story.append(title)

                doc.build(story)
            else:
                df = pd.DataFrame({"Note": ["Placeholder user report"]})
                df.to_csv(filepath, index=False)

            logger.info(f"User report generated: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating user report: {e}")
            raise

    async def generate_department_summary(
        self, date: str, format: str = "pdf"
    ) -> str:
        """
        Generate department-wise attendance summary

        Args:
            date: Date string (YYYY-MM-DD)
            format: Output format

        Returns:
            Path to generated report
        """
        try:
            filename = f"department_summary_{date}.{format}"
            filepath = self.output_dir / filename

            # In production, aggregate by department
            logger.info(f"Department summary report generated: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating department summary: {e}")
            raise
