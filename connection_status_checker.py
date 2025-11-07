"""
Connection Status Checker - Tool to check if contacted profiles have accepted connection requests
Tracks connection progress and updates the contacted_profiles.json file
"""

import requests
import json
import os
from typing import Dict, Optional, List
from datetime import datetime, timedelta


class ConnectionStatusChecker:
    """
    Checks the status of sent connection requests on LinkedIn
    """

    def __init__(self, api_key: str, dsn: str, account_id: str, tracking_file: str = "contacted_profiles.json"):
        """
        Initialize the connection status checker

        Args:
            api_key: Your Unipile API key
            dsn: Your Unipile DSN
            account_id: Your LinkedIn account ID in Unipile
            tracking_file: JSON file to track contacted profiles
        """
        self.api_key = api_key
        self.dsn = dsn
        self.account_id = account_id
        self.base_url = f"https://{dsn}/api/v1"
        self.headers = {
            'X-API-KEY': api_key,
            'accept': 'application/json',
            'content-type': 'application/json'
        }
        self.tracking_file = tracking_file

    def _get_linkedin_account_id(self) -> Optional[str]:
        """
        Get the first LinkedIn account ID from Unipile

        Returns:
            LinkedIn account ID if found, None otherwise
        """
        try:
            response = requests.get(
                f"{self.base_url}/accounts",
                headers=self.headers
            )

            if response.status_code == 200:
                data = response.json()
                accounts = data.get('items', [])

                for account in accounts:
                    if account.get('type') == 'LINKEDIN':
                        return account.get('id')

                print("❌ No LinkedIn account found. Please connect your LinkedIn account first.")
                return None
            else:
                print(f"❌ Error getting accounts: {response.status_code}")
                return None

        except Exception as e:
            print(f"❌ Exception getting LinkedIn account ID: {str(e)}")
            return None

    def get_sent_invitations(self, debug: bool = False) -> Dict[str, Dict]:
        """
        Get list of all pending invitations sent via Unipile

        Endpoint: GET /users/invite/sent

        Args:
            debug: If True, prints response structure for debugging

        Returns:
            Dictionary mapping profile_id to invitation data
        """
        try:
            response = requests.get(
                f"{self.base_url}/users/invite/sent",
                headers=self.headers,
                params={"account_id": self.account_id}
            )

            if response.status_code == 200:
                data = response.json()

                if debug:
                    print(f"\n   [DEBUG] /users/invite/sent response structure:")
                    print(f"   Keys: {data.keys()}")
                    if 'items' in data and data['items']:
                        print(f"   First invitation keys: {data['items'][0].keys() if data['items'] else 'No items'}")

                invitations = data.get('items', [])

                # Map by provider_id for easy lookup
                invitations_map = {}
                for invitation in invitations:
                    # The Unipile API uses 'invited_user_id' for invitations
                    provider_id = (invitation.get('invited_user_id') or
                                 invitation.get('user_provider_id') or
                                 invitation.get('provider_id'))
                    if provider_id:
                        invitations_map[provider_id] = invitation

                print(f"   ✅ Fetched {len(invitations_map)} pending invitations")
                return invitations_map
            else:
                print(f"   ⚠️  Could not fetch pending invitations (status: {response.status_code})")
                print(f"   Response: {response.text}")
                return {}

        except Exception as e:
            print(f"   ❌ Exception getting sent invitations: {str(e)}")
            return {}

    def get_user_relations(self, debug: bool = False) -> Dict[str, Dict]:
        """
        Get list of all relations (connections) for the LinkedIn account via Unipile

        Endpoint: GET /users/relations

        Args:
            debug: If True, prints response structure for debugging

        Returns:
            Dictionary mapping profile_id to relation data
        """
        try:
            response = requests.get(
                f"{self.base_url}/users/relations",
                headers=self.headers,
                params={"account_id": self.account_id}
            )

            if response.status_code == 200:
                data = response.json()

                if debug:
                    print(f"\n   [DEBUG] /users/relations response structure:")
                    print(f"   Keys: {data.keys()}")
                    if 'items' in data and data['items']:
                        print(f"   First item keys: {data['items'][0].keys() if data['items'] else 'No items'}")

                # Try different possible field names for items
                relations = data.get('items', data.get('relations', data.get('connections', [])))

                # Map by provider_id for easy lookup
                relations_map = {}
                for relation in relations:
                    # The Unipile API uses 'member_id' for relations
                    provider_id = (relation.get('member_id') or
                                 relation.get('user_provider_id') or
                                 relation.get('provider_id') or
                                 relation.get('id'))
                    if provider_id:
                        relations_map[provider_id] = relation

                print(f"   ✅ Fetched {len(relations_map)} total connections")
                return relations_map
            else:
                print(f"   ⚠️  Could not fetch relations (status: {response.status_code})")
                print(f"   Response: {response.text}")
                return {}

        except Exception as e:
            print(f"   ❌ Exception getting user relations: {str(e)}")
            return {}

    def check_profile_connection_status(self, profile_id: str, invitations_map: Dict = None, relations_map: Dict = None) -> Optional[str]:
        """
        Check the connection status of a specific profile

        Compares against sent invitations and current relations to determine status:
        - If in relations_map → 'connected' (they accepted!)
        - If in invitations_map → 'pending' (still waiting)
        - Otherwise → 'not_connected'

        Args:
            profile_id: The LinkedIn profile ID (provider_id format)
            invitations_map: Pre-fetched invitations map for efficiency
            relations_map: Pre-fetched relations map for efficiency

        Returns:
            Connection status string: 'connected', 'pending', or 'not_connected'
        """
        # Fetch maps if not provided (only happens on first call for efficiency)
        if invitations_map is None:
            invitations_map = self.get_sent_invitations()
        if relations_map is None:
            relations_map = self.get_user_relations()

        # Check if they're in relations (connected)
        if profile_id in relations_map:
            return 'connected'

        # Check if invitation is still pending
        if profile_id in invitations_map:
            return 'pending'

        # Not in either list - either rejected, withdrawn, or not sent
        return 'not_connected'

    def update_contacted_profiles_status(self) -> Dict[str, int]:
        """
        Check and update the status of all contacted profiles in the tracking file

        Returns:
            Dictionary with counts: {'checked': X, 'connected': Y, 'pending': Z, 'not_connected': A}
        """
        if not os.path.exists(self.tracking_file):
            print(f"Tracking file {self.tracking_file} not found")
            return {'checked': 0, 'connected': 0, 'pending': 0, 'not_connected': 0}

        # Load the tracking file
        with open(self.tracking_file, 'r') as f:
            data = json.load(f)

        stats = {
            'checked': 0,
            'connected': 0,
            'pending': 0,
            'not_connected': 0,
            'errors': 0
        }

        profiles = data.get('profiles', [])
        total_profiles = len(profiles)

        print(f"\n🔍 Checking {total_profiles} profiles...")
        print("=" * 60)

        # Fetch the maps once for efficiency (instead of on every check)
        print("\n📥 Fetching data from LinkedIn...")
        invitations_map = self.get_sent_invitations(debug=False)
        relations_map = self.get_user_relations(debug=False)
        print("=" * 60)

        # Check each profile that hasn't been marked as connected yet
        for i, profile in enumerate(profiles, 1):
            profile_id = profile.get('profile_id')
            name = profile.get('name', 'Unknown')
            current_status = profile.get('status', 'contacted')

            # Skip if already marked as connected, rejected, or no_response
            if current_status in ['connected', 'rejected', 'no_response']:
                print(f"[{i}/{total_profiles}] ⏭️  Skipping {name} (already {current_status})")
                continue

            # Check the current connection status (pass pre-fetched maps for efficiency)
            print(f"[{i}/{total_profiles}] 🔎 Checking {name}...", end=" ", flush=True)

            connection_status = self.check_profile_connection_status(profile_id, invitations_map, relations_map)
            stats['checked'] += 1

            if connection_status is None:
                print("⚠️  Status unknown")
                stats['errors'] += 1
                continue

            # Map the connection status to our tracking status
            if connection_status == 'connected':
                profile['status'] = 'connected'
                profile['connection_timestamp'] = datetime.now().isoformat()
                stats['connected'] += 1
                print(f"✅ CONNECTED")
            elif connection_status == 'pending':
                profile['status'] = 'contacted'  # Still awaiting response
                stats['pending'] += 1
                print(f"⏳ PENDING")
            else:
                profile['status'] = 'not_connected'
                stats['not_connected'] += 1
                print(f"❌ NOT CONNECTED")

            # Update last_checked timestamp
            profile['last_checked'] = datetime.now().isoformat()

        # Update metadata
        data['metadata']['last_updated'] = datetime.now().isoformat()
        data['metadata']['total_connected'] = sum(
            1 for p in data['profiles'] if p.get('status') == 'connected'
        )
        data['metadata']['total_contacted'] = len(data['profiles'])

        if data['metadata']['total_contacted'] > 0:
            data['metadata']['connection_rate'] = round(
                data['metadata']['total_connected'] / data['metadata']['total_contacted'], 3
            )

        # Save the updated tracking file
        with open(self.tracking_file, 'w') as f:
            json.dump(data, f, indent=2)

        print("=" * 60)
        print(f"\n📊 Status Update Summary:")
        print(f"   Total Checked: {stats['checked']}")
        print(f"   Connected: {stats['connected']}")
        print(f"   Pending: {stats['pending']}")
        print(f"   Not Connected: {stats['not_connected']}")
        print(f"   Errors: {stats['errors']}")
        print(f"\n✅ Total Connected: {data['metadata']['total_connected']}/{data['metadata']['total_contacted']}")
        print(f"📈 Connection Rate: {data['metadata']['connection_rate'] * 100:.1f}%\n")

        return stats

    def get_connection_insights(self) -> Dict:
        """
        Generate insights from the contacted profiles data

        Returns:
            Dictionary with insights about connection progress
        """
        if not os.path.exists(self.tracking_file):
            return {}

        with open(self.tracking_file, 'r') as f:
            data = json.load(f)

        profiles = data.get('profiles', [])
        now = datetime.now()

        insights = {
            'total_contacted': len(profiles),
            'total_connected': sum(1 for p in profiles if p.get('status') == 'connected'),
            'total_pending': sum(1 for p in profiles if p.get('status') == 'contacted'),
            'total_rejected': sum(1 for p in profiles if p.get('status') == 'rejected'),
            'total_no_response': sum(1 for p in profiles if p.get('status') == 'no_response'),
            'with_message': sum(1 for p in profiles if p.get('message_sent')),
            'without_message': sum(1 for p in profiles if not p.get('message_sent')),
            'avg_days_to_connect': 0
        }

        # Calculate average days to connection for connected profiles
        connected_profiles = [p for p in profiles if p.get('status') == 'connected']
        if connected_profiles:
            total_days = 0
            for p in connected_profiles:
                if p.get('contact_timestamp') and p.get('connection_timestamp'):
                    contact_dt = datetime.fromisoformat(p['contact_timestamp'].replace('Z', '+00:00'))
                    connection_dt = datetime.fromisoformat(p['connection_timestamp'].replace('Z', '+00:00'))
                    total_days += (connection_dt - contact_dt).days
            insights['avg_days_to_connect'] = round(total_days / len(connected_profiles), 1)

        # Calculate connection rate
        if insights['total_contacted'] > 0:
            insights['connection_rate'] = round(
                insights['total_connected'] / insights['total_contacted'], 3
            )
        else:
            insights['connection_rate'] = 0

        # Find most successful companies (by connection rate)
        companies = {}
        for p in profiles:
            company = p.get('company', 'Unknown')
            if company not in companies:
                companies[company] = {'total': 0, 'connected': 0}
            companies[company]['total'] += 1
            if p.get('status') == 'connected':
                companies[company]['connected'] += 1

        insights['companies'] = {
            company: round(data['connected'] / data['total'], 3)
            for company, data in sorted(
                companies.items(),
                key=lambda x: x[1]['connected'] / x[1]['total'] if x[1]['total'] > 0 else 0,
                reverse=True
            )[:5]  # Top 5 companies
        }

        return insights


# Tool function for agent use
def check_linkedin_connection_progress(show_insights: bool = True) -> str:
    """
    Check and update the progress of LinkedIn connection requests
    This is the main agent-callable function

    Args:
        show_insights: Whether to show detailed insights about connection progress

    Returns:
        String summary of the check results
    """
    import os
    from dotenv import load_dotenv

    load_dotenv()

    api_key = os.getenv("UNIPILE_API_KEY")
    dsn = os.getenv("UNIPILE_DSN")

    if not all([api_key, dsn]):
        return "❌ Missing required environment variables: UNIPILE_API_KEY or UNIPILE_DSN"

    # Get the account_id dynamically (same as linkedin_tool.py does)
    checker = ConnectionStatusChecker(api_key, dsn, "")  # Will fetch account_id
    account_id = checker._get_linkedin_account_id()

    if not account_id:
        return "❌ Could not retrieve LinkedIn account ID. Make sure your LinkedIn account is connected in Unipile."

    # Reinitialize with the retrieved account_id
    checker = ConnectionStatusChecker(api_key, dsn, account_id)
    stats = checker.update_contacted_profiles_status()

    if show_insights:
        insights = checker.get_connection_insights()
        insights_str = f"""
📈 Connection Insights:
- Total Contacted: {insights.get('total_contacted', 0)}
- Connected: {insights.get('total_connected', 0)}
- Pending: {insights.get('total_pending', 0)}
- Rejected: {insights.get('total_rejected', 0)}
- No Response: {insights.get('total_no_response', 0)}
- With Message: {insights.get('with_message', 0)}
- Without Message: {insights.get('without_message', 0)}
- Connection Rate: {insights.get('connection_rate', 0) * 100:.1f}%
- Avg Days to Connect: {insights.get('avg_days_to_connect', 0)} days
"""
        return insights_str

    return f"✅ Checked {stats['checked']} profiles. Connected: {stats['connected']}, Pending: {stats['pending']}"
