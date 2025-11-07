"""
LinkedIn Tool - Wrapper for LinkedIn automation to be used by AI agents
Provides structured tool functions for searching and connecting with LinkedIn professionals
"""

import requests
import json
import time
import random
import os
from typing import List, Dict, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class LinkedInProfile:
    """Data class to represent a LinkedIn profile"""
    id: str
    name: str
    headline: str
    location: str
    company: str
    profile_url: str
    connection_status: str


class LinkedInOutreachSystem:
    """
    A system to search for and connect with professionals on LinkedIn
    using the Unipile API
    """

    def __init__(self, api_key: str, dsn: str, account_id: str, tracking_file: str = "contacted_profiles.json"):
        """
        Initialize the LinkedIn outreach system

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
        self.contacted_profiles = self._load_contacted_profiles()

    def _load_contacted_profiles(self) -> Set[str]:
        """Load the set of already contacted profile IDs from new JSON structure"""
        if os.path.exists(self.tracking_file):
            with open(self.tracking_file, 'r') as f:
                data = json.load(f)
                # Support both old and new structure
                contacted_ids = data.get('contacted_ids', data.get('contacted', []))
                return set(contacted_ids)
        return set()

    def _save_contacted_profile(self, profile_id: str, profile_name: str, message: Optional[str] = None,
                                headline: str = "", company: str = "", location: str = ""):
        """Save a contacted profile ID to the tracking file with full details (new JSON structure)"""
        self.contacted_profiles.add(profile_id)

        # Load existing data with new structure
        data = self._initialize_new_structure()
        if os.path.exists(self.tracking_file):
            with open(self.tracking_file, 'r') as f:
                data = json.load(f)

        # Add to contacted_ids list
        if 'contacted_ids' not in data:
            data['contacted_ids'] = []
        if profile_id not in data['contacted_ids']:
            data['contacted_ids'].append(profile_id)

        # Add to profiles with full details (new structure)
        if 'profiles' not in data:
            data['profiles'] = []

        # Check if profile already exists
        existing_profile = None
        for p in data['profiles']:
            if p.get('profile_id') == profile_id:
                existing_profile = p
                break

        if existing_profile:
            # Update existing profile
            existing_profile['contact_timestamp'] = datetime.now().isoformat()
            if message:
                existing_profile['message_sent'] = message
        else:
            # Create new profile entry
            profile_entry = {
                'profile_id': profile_id,
                'name': profile_name,
                'headline': headline,
                'company': company,
                'location': location,
                'message_sent': message,
                'contact_timestamp': datetime.now().isoformat(),
                'status': 'contacted',
                'connection_timestamp': None,
                'days_old': 0,
                'last_checked': datetime.now().isoformat()
            }
            data['profiles'].append(profile_entry)

        # Update metadata
        if 'metadata' not in data:
            data['metadata'] = self._initialize_metadata()
        data['metadata']['last_updated'] = datetime.now().isoformat()
        data['metadata']['total_contacted'] = len(data['profiles'])

        # Save back to file
        with open(self.tracking_file, 'w') as f:
            json.dump(data, f, indent=2)

    def _initialize_new_structure(self) -> Dict:
        """Initialize the new JSON structure with default values"""
        return {
            'metadata': self._initialize_metadata(),
            'contacted_ids': [],
            'profiles': []
        }

    def _initialize_metadata(self) -> Dict:
        """Initialize metadata section"""
        return {
            'last_updated': datetime.now().isoformat(),
            'total_contacted': 0,
            'total_connected': 0,
            'total_rejected': 0,
            'total_no_response': 0,
            'connection_rate': 0
        }

    def is_already_contacted(self, profile_id: str) -> bool:
        """Check if a profile has already been contacted"""
        return profile_id in self.contacted_profiles

    def get_accounts(self) -> List[Dict]:
        """
        Get list of connected accounts

        Returns:
            List of account dictionaries
        """
        try:
            response = requests.get(
                f"{self.base_url}/accounts",
                headers=self.headers
            )

            if response.status_code == 200:
                data = response.json()
                return data.get('items', [])
            else:
                print(f"Error getting accounts: {response.status_code} - {response.text}")
                return []

        except Exception as e:
            print(f"Exception getting accounts: {str(e)}")
            return []

    def get_linkedin_account_id(self) -> Optional[str]:
        """
        Get the first LinkedIn account ID

        Returns:
            LinkedIn account ID if found, None otherwise
        """
        accounts = self.get_accounts()

        for account in accounts:
            if account.get('type') == 'LINKEDIN':
                return account.get('id')

        print("No LinkedIn account found. Please connect your LinkedIn account first.")
        return None

    def search_professionals(self,
                           role_keywords: str,
                           location: Optional[str] = None,
                           company_keywords: Optional[str] = None,
                           api_type: str = "classic",
                           limit: int = 50,
                           cursor: Optional[str] = None) -> tuple[List[LinkedInProfile], Optional[str]]:
        """
        Search for professionals based on role keywords

        Args:
            role_keywords: Keywords for the role (e.g., "recruiter", "hiring manager", "software engineer")
            location: Optional location filter
            company_keywords: Optional company name keywords
            api_type: Type of LinkedIn API ("classic", "sales_navigator", "recruiter")
            limit: Maximum number of results to return
            cursor: Cursor for pagination (from previous response)

        Returns:
            Tuple of (List of LinkedInProfile objects, next cursor for pagination)
        """
        search_params = {
            "api": api_type,
            "category": "people",
            "keywords": role_keywords
        }

        # Add location if provided
        if location:
            location_id = self._get_location_id(location)
            if location_id:
                search_params["location"] = [location_id]

        # Add company filter if provided (convert name to ID)
        if company_keywords:
            company_id = self._get_company_id(company_keywords)
            if company_id:
                search_params["company"] = [company_id]

        # Build query params
        query_params = {"account_id": self.account_id}
        if cursor:
            query_params["cursor"] = cursor

        try:
            response = requests.post(
                f"{self.base_url}/linkedin/search",
                headers=self.headers,
                params=query_params,
                json=search_params
            )

            if response.status_code == 200:
                data = response.json()
                profiles = []

                # Parse the response and create LinkedInProfile objects
                for item in data.get('items', [])[:limit]:
                    profile = LinkedInProfile(
                        id=item.get('id', ''),
                        name=item.get('name', ''),
                        headline=item.get('headline', ''),
                        location=item.get('location', ''),
                        company=item.get('company', ''),
                        profile_url=item.get('profile_url', ''),
                        connection_status=item.get('connection_status', 'unknown')
                    )
                    profiles.append(profile)

                # Get the next cursor for pagination
                next_cursor = data.get('cursor', None)

                return profiles, next_cursor
            else:
                print(f"Error searching profiles: {response.status_code} - {response.text}")
                return [], None

        except Exception as e:
            print(f"Exception during search: {str(e)}")
            return [], None

    def _get_location_id(self, location_name: str) -> Optional[str]:
        """
        Get location ID for a given location name

        Args:
            location_name: Name of the location

        Returns:
            Location ID if found, None otherwise
        """
        try:
            response = requests.get(
                f"{self.base_url}/linkedin/search/parameters",
                headers=self.headers,
                params={
                    "account_id": self.account_id,
                    "type": "LOCATION",
                    "keywords": location_name,
                    "limit": 5
                }
            )

            if response.status_code == 200:
                data = response.json()
                items = data.get('items', [])
                if items:
                    return items[0].get('id')
            return None

        except Exception as e:
            print(f"Error getting location ID: {str(e)}")
            return None

    def _get_company_id(self, company_name: str) -> Optional[str]:
        """
        Get company ID for a given company name

        Args:
            company_name: Name of the company

        Returns:
            Company ID if found, None otherwise
        """
        try:
            response = requests.get(
                f"{self.base_url}/linkedin/search/parameters",
                headers=self.headers,
                params={
                    "account_id": self.account_id,
                    "type": "COMPANY",
                    "keywords": company_name,
                    "limit": 5
                }
            )

            if response.status_code == 200:
                data = response.json()
                items = data.get('items', [])
                if items:
                    # Return the first match
                    company_id = items[0].get('id')
                    company_title = items[0].get('title', company_name)
                    print(f"   🏢 Found company: {company_title} (ID: {company_id})")
                    return company_id
            return None

        except Exception as e:
            print(f"Error getting company ID: {str(e)}")
            return None

    def send_connection_request(self,
                              profile_id: str,
                              profile_name: str = "Unknown",
                              message: str = None,
                              headline: str = "",
                              company: str = "",
                              location: str = "") -> bool:
        """
        Send a connection request to a profile

        Args:
            profile_id: LinkedIn provider_id (internal LinkedIn ID)
            profile_name: Name of the profile (for tracking)
            message: Optional personalized message
            headline: Profile headline
            company: Profile company
            location: Profile location

        Returns:
            True if successful, False otherwise
        """
        try:
            # Prepare the invitation payload
            payload = {
                "provider_id": profile_id,
                "account_id": self.account_id
            }

            if message:
                payload["message"] = message

            # Send invitation using the correct endpoint from documentation
            response = requests.post(
                f"{self.base_url}/users/invite",
                headers=self.headers,
                json=payload
            )

            if response.status_code in [200, 201]:
                print(f"✅ Connection request sent successfully!")
                # Save to tracking file with full details including message
                self._save_contacted_profile(profile_id, profile_name, message, headline, company, location)
                return True
            else:
                print(f"❌ Failed to send connection request: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            print(f"Exception sending connection request: {str(e)}")
            return False


# ============================================================================
# TOOL FUNCTIONS FOR AGENT USE
# ============================================================================

def find_and_connect_to_professionals(
    role: str,
    company: Optional[str] = None,
    city: Optional[str] = None,
    country: Optional[str] = None,
    personalized_message: Optional[str] = None,
    exclude_university: bool = True,
    num_connections: int = 1
) -> str:
    """
    Find and connect with professionals based on flexible criteria.
    This is the main agent-callable function.

    Args:
        role: Role/title to search for (e.g., "Software Engineer", "Technical Recruiter")
        company: Optional company name (e.g., "Google", "Datadog")
        city: Optional city name (e.g., "Chicago", "New York")
        country: Optional country name (e.g., "United States", "Canada")
        personalized_message: Custom personalized message to send (use {first_name} placeholder). If not provided, no message is sent.
        exclude_university: Whether to filter out university-related profiles (default: True)
        num_connections: Number of profiles to connect with (default: 1)

    Returns:
        String describing the results of the connection attempts
    """
    # Load configuration from environment
    api_key = os.getenv('UNIPILE_API_KEY')
    dsn = os.getenv('UNIPILE_DSN')

    if not api_key or not dsn:
        return "Error: UNIPILE_API_KEY and UNIPILE_DSN environment variables not set"

    # Initialize the outreach system
    outreach = LinkedInOutreachSystem(api_key, dsn, "")

    # Get LinkedIn account ID automatically
    account_id = outreach.get_linkedin_account_id()
    if not account_id:
        return "Error: No LinkedIn account found. Please connect your LinkedIn account to Unipile first."

    # Update the account ID
    outreach.account_id = account_id

    # Build search description
    search_parts = [role]
    if company:
        search_parts.append(f"at {company}")
    if city and country:
        search_parts.append(f"in {city}, {country}")
    elif city:
        search_parts.append(f"in {city}")
    elif country:
        search_parts.append(f"in {country}")
    search_description = " ".join(search_parts)

    print(f"\n🔍 Searching for: {search_description}")
    print("=" * 50)

    # Fetch multiple pages using cursor-based pagination
    all_profiles = []
    cursor = None

    # Combine city and country for location search
    location_query = None
    if city and country:
        location_query = f"{city}, {country}"
    elif city:
        location_query = city
    elif country:
        location_query = country

    # Fetch pages until we have enough profiles
    pages_to_fetch = 5
    for page in range(pages_to_fetch):
        print(f"📄 Fetching page {page + 1}...")
        profiles, next_cursor = outreach.search_professionals(
            role_keywords=role,
            location=location_query,
            company_keywords=company,
            limit=10,
            cursor=cursor
        )

        if profiles:
            all_profiles.extend(profiles)
            cursor = next_cursor

            if not next_cursor:
                print(f"   📍 Reached end of results")
                break
        else:
            break

    if not all_profiles:
        return f"❌ No profiles found for: {search_description}"

    print(f"✅ Found {len(all_profiles)} total profiles from search")

    # Filter profiles
    filtered_profiles = []
    for profile in all_profiles:
        # Skip if already contacted
        if outreach.is_already_contacted(profile.id):
            print(f"⏭️  Skipping {profile.name} - Already contacted")
            continue

        headline_lower = profile.headline.lower()
        company_lower = profile.company.lower()

        # Skip university profiles if requested
        if exclude_university:
            university_keywords = ['university', 'college', 'campus', 'student']
            if any(keyword in headline_lower or keyword in company_lower for keyword in university_keywords):
                print(f"⏭️  Skipping {profile.name} - University-related")
                continue

        filtered_profiles.append(profile)

    if not filtered_profiles:
        return f"❌ No new profiles found for: {search_description}. Already contacted {len(outreach.contacted_profiles)} profiles."

    # Connect to requested number of profiles
    connected = 0
    failed = 0
    results = []

    for profile in filtered_profiles[:num_connections]:
        print(f"\n📤 Sending connection request to: {profile.name}")
        print(f"   Company: {profile.company}")
        print(f"   Headline: {profile.headline}")
        print(f"   Location: {profile.location}")

        message = None
        if personalized_message:
            first_name = profile.name.split()[0] if profile.name else profile.name
            # Replace {first_name} placeholder with actual first name
            message = personalized_message.replace("{first_name}", first_name)
            print(f"   Message preview: {message[:100]}...")

        success = outreach.send_connection_request(
            profile.id,
            profile.name,
            message,
            profile.headline,
            profile.company,
            profile.location
        )

        if success:
            connected += 1
            results.append(f"✅ Connected with {profile.name}")
        else:
            failed += 1
            results.append(f"❌ Failed to connect with {profile.name}")

        # Add delay between requests (except for the last one)
        if profile != filtered_profiles[-1]:
            # delay = random.randint(30, 60)
            # print(f"⏳ Waiting {delay} seconds before next request...")
            # time.sleep(delay)
            delay = 5
            print(f"⏳ Waiting {delay} seconds before next request...")
            time.sleep(delay)

    # Return summary
    summary = f"\n📊 Connection Results:\n"
    summary += f"   ✅ Successfully connected: {connected}\n"
    summary += f"   ❌ Failed: {failed}\n"
    summary += f"   📋 Details:\n"
    for result in results:
        summary += f"      {result}\n"

    return summary
