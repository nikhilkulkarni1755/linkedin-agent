"""
Analytics tool for tracking LinkedIn connection request statistics.
Provides insights into connection activity, success rates, and trends.
"""

from datetime import datetime
from typing import Dict, List, Optional
import json
import os


class ConnectionRequestAnalytics:
    """Analyzes connection request history from contacted_profiles.json"""

    def __init__(self, tracking_file: str = "contacted_profiles.json"):
        """
        Initialize the analytics engine.

        Args:
            tracking_file: Path to the contacted_profiles.json file
        """
        self.tracking_file = tracking_file
        self._data = self._load_data()

    def _load_data(self) -> Dict:
        """Load the contacted profiles data from JSON file."""
        if not os.path.exists(self.tracking_file):
            return {"metadata": {}, "profiles": [], "contacted_ids": []}

        try:
            with open(self.tracking_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading {self.tracking_file}: {e}")
            return {"metadata": {}, "profiles": [], "contacted_ids": []}

    def count_requests_by_date(self, target_date: Optional[str] = None) -> int:
        """
        Count total connection requests sent on a given date.
        Only successful requests are recorded in contacted_profiles.json.

        Args:
            target_date: Date in format 'YYYY-MM-DD'. If None, uses today's date.

        Returns:
            Count of requests sent
        """
        if target_date is None:
            target_date = datetime.now().strftime('%Y-%m-%d')

        count = 0
        # Use the new 'profiles' array with 'contact_timestamp' field
        for profile in self._data.get("profiles", []):
            contact_timestamp = profile.get("contact_timestamp", "")
            date_part = contact_timestamp.split("T")[0] if "T" in contact_timestamp else contact_timestamp

            if date_part == target_date:
                count += 1

        return count

    def get_requests_breakdown_by_date(self, target_date: Optional[str] = None) -> Dict[str, int]:
        """
        Get the total requests sent for a given date.

        Args:
            target_date: Date in format 'YYYY-MM-DD'. If None, uses today's date.

        Returns:
            Dict with keys: 'date', 'total'
        """
        if target_date is None:
            target_date = datetime.now().strftime('%Y-%m-%d')

        total = self.count_requests_by_date(target_date)

        return {
            "date": target_date,
            "total": total
        }

    def get_statistics_for_last_n_days(self, days: int = 7) -> List[Dict]:
        """
        Get connection statistics for the last N days.

        Args:
            days: Number of past days to analyze

        Returns:
            List of daily statistics dicts
        """
        from datetime import timedelta
        stats = []
        for i in range(days):
            delta_days = days - 1 - i
            target_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            target_date = (target_date - timedelta(days=delta_days)).strftime('%Y-%m-%d')

            daily_stats = self.get_requests_breakdown_by_date(target_date)
            if daily_stats["total"] > 0:  # Only include days with activity
                stats.append(daily_stats)

        return stats


# Agent-callable function
def count_successful_connection_requests(date: Optional[str] = None) -> str:
    """
    Tool function: Count connection requests sent on a specific date.

    Args:
        date: Target date in format 'YYYY-MM-DD'. If not provided, uses today's date.

    Returns:
        String with the count of requests sent
    """
    analytics = ConnectionRequestAnalytics()
    breakdown = analytics.get_requests_breakdown_by_date(date)

    date_display = date or datetime.now().strftime('%Y-%m-%d')
    result = f"Connection requests sent on {date_display}: {breakdown['total']}"

    return result


def get_weekly_connection_statistics() -> str:
    """
    Tool function: Get connection request statistics for the last 7 days.

    Returns:
        String with weekly statistics summary
    """
    analytics = ConnectionRequestAnalytics()
    stats = analytics.get_statistics_for_last_n_days(7)

    if not stats:
        return "No connection activity in the last 7 days."

    result = "Weekly Connection Statistics (Last 7 Days):\n"
    total_requests = 0

    for day_stat in stats:
        result += f"  {day_stat['date']}: {day_stat['total']} requests\n"
        total_requests += day_stat['total']

    result += f"\nWeekly Total: {total_requests} requests"

    return result
