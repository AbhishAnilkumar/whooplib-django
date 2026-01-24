import requests
from django.conf import settings
from datetime import datetime, timedelta
from django.utils import timezone
from .exceptions import (
    WhoopAPIError,
    TokenExpiredError,
    RateLimitError,
    WhoopAuthenticationError
)

class WhoopClient:

    BASE_URL = "https://api.prod.whoop.com/developer/v2"
    TOKEN_URL = "https://api.prod.whoop.com/oauth/oauth2/token"

    def __init__(self, whoop_user=None, access_token=None, refresh_token= None, client_id=None, client_secret=None):

        if whoop_user:
            self.whoop_user = whoop_user
            self._access_token = None
            self._refresh_token = None 
        elif access_token and refresh_token:
            self.whoop_user = None
            self._access_token = access_token
            self._refresh_token = refresh_token
        else:
            raise ValueError(
                "Either whoop_user OR (access_token AND refresh_token) must be provided"
            )

        self.client_id = client_id or self._get_setting('WHOOP_CLIENT_ID')
        self.client_secret = client_secret or self._get_setting('WHOOP_CLIENT_SECRET')

    @classmethod
    def from_whoop_user(cls, whoop_user):
        return cls (whoop_user=whoop_user)

    def _get_setting(self, key):
        try:
            return getattr(settings, key, None)
        except ImportError:
            return None

    @property
    def access_token(self):
        if self.whoop_user:
            return self.whoop_user.access_token
        return self._access_token
    
    @property
    def refresh_token(self):
        if self.whoop_user:
            return self.whoop_user.refresh_token
        return self._refresh_token

    def _get_headers(self):
        return {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
    
    def _ensure_valid_token(self):
        if self.whoop_user and self.whoop_user.needs_refresh:
            self.refresh_token()

    def refresh_token(self):
        if not self.client_id or not self.client_secret:
            raise WhoopAuthenticationError(
                "Client ID and Secret are required for token refresh. "
                "Set WHOOP_CLIENT_ID and WHOOP_CLIENT_SECRET in settings."
            )
        
        data = {
            'grant_type': 'refresh_token',
            'refresh_token': self.whoop_user.refresh_token if self.whoop_user else self._refresh_token,
            'client_id': self.client_id,
            'client_secret': self.client_secret,
        }

        try:
            response = requests.post(self.TOKEN_URL, data=data, timeout=10)
            response.raise_for_status()
            tokens = response.json()
            
            new_access_token = tokens['access_token']
            new_refresh_token = tokens.get('refresh_token', self.refresh_token if self.whoop_user else self._refresh_token)
            expires_in = tokens.get('expires_in', 3600)
            
            if self.whoop_user:
                self.whoop_user.access_token = new_access_token
                self.whoop_user.refresh_token = new_refresh_token
                self.whoop_user.token_expires_at = timezone.now() + timedelta(seconds=expires_in)
                self.whoop_user.save()
                print("Saved to db")
            else:
                self._access_token = new_access_token
                self._refresh_token = new_refresh_token
                print("Saved token files")
            return tokens
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                raise TokenExpiredError("Refresh token is invalid or expired")
            raise WhoopAPIError(f"Failed to refresh token: {e}")
        except requests.exceptions.RequestException as e:
            raise WhoopAPIError(f"Network error during token refresh: {e}")

    def _requests(self, method, endpoint, params=None, data=None, retries = 3):
        self._ensure_valid_token()
        url = f"{self.BASE_URL}{endpoint}"
        headers = self._get_headers()

        for attempt in range(retries):
            try:
                response = requests.request(method=method, url=url, headers=headers, params=params, json=data, timeout=30)
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', 60))
                    raise RateLimitError(f"Rate Limited. Retry after {retry_after} seconds")

                if response.status_code == 401:
                    if attempt < retries - 1 and self.whoop_user:
                        self.refresh_token()
                        headers = self._get_headers()
                        continue
                    raise TokenExpiredError("Authentication Failed after token refresh")
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                if attempt < retries - 1:
                    continue
                raise WhoopAPIError(f"Request failed {e}")

        raise WhoopAPIError(f"Failed after {retries} retries")

    def get(self, endpoint, params= None):
        return self._requests('GET', endpoint, params=params)

    def post(self, endpoint, data=None):
        return self._requests('POST', endpoint, data=data)


# WHOOP API V2 ENDPOINTS
        
    def get_user_profile(self):
        return self.get('/user/profile/basic')

    def get_recovery(self, start=None, end=None, limit=25, next_token=None):
        params = {'limit':limit}

        if start:
            if isinstance(start, datetime):
                start = start.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params["start"] = start
        if end:
            if isinstance(end, datetime):
                end = end.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params["end"] = end

        if next_token:
            params['next_token'] = next_token

        return self.get('/recovery', params=params)

    def get_all_recovery(self, start=None, end=None):
        all_records = []
        next_token = None
        
        while True:
            response = self.get_recovery(
                start=start,
                end=end,
                next_token=next_token
            )
            
            all_records.extend(response.get('records', []))
            next_token = response.get('next_token')
            
            if not next_token:
                break
        
        return all_records
    
    def get_sleep(self, start=None, end=None, limit=25, next_token=None):
        params = {'limit': limit}
        
        if start:
            if isinstance(start, datetime):
                start = start.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['start'] = start
            
        if end:
            if isinstance(end, datetime):
                end = end.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['end'] = end
            
        if next_token:
            params['next_token'] = next_token
            
        return self.get('/activity/sleep', params=params)
    
    def get_all_sleep(self, start=None, end=None):
        all_records = []
        next_token = None
        
        while True:
            response = self.get_sleep(
                start=start,
                end=end,
                next_token=next_token
            )
            
            all_records.extend(response.get('records', []))
            next_token = response.get('next_token')
            
            if not next_token:
                break
        
        return all_records

    def get_workout(self, start=None, end=None, limit=25, next_token=None):
        
        params = {'limit': limit}
        
        if start:
            if isinstance(start, datetime):
                start = start.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['start'] = start
            
        if end:
            if isinstance(end, datetime):
                end = end.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['end'] = end
            
        if next_token:
            params['next_token'] = next_token
            
        return self.get('/activity/workout', params=params)
    
    def get_all_workouts(self, start=None, end=None):
        all_records = []
        next_token = None
        
        while True:
            response = self.get_workout(
                start=start,
                end=end,
                next_token=next_token
            )
            
            all_records.extend(response.get('records', []))
            next_token = response.get('next_token')
            
            if not next_token:
                break
        
        return all_records
    
    def get_cycle(self, start=None, end=None, limit=25, next_token=None):
        params = {'limit': limit}
        
        if start:
            if isinstance(start, datetime):
                start = start.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['start'] = start
            
        if end:
            if isinstance(end, datetime):
                end = end.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['end'] = end
            
        if next_token:
            params['next_token'] = next_token
            
        return self.get('/cycle', params=params)
    
    def get_all_cycles(self, start=None, end=None):
        all_records = []
        next_token = None
        
        while True:
            response = self.get_cycle(
                start=start,
                end=end,
                next_token=next_token
            )
            
            all_records.extend(response.get('records', []))
            next_token = response.get('next_token')
            
            if not next_token:
                break
        
        return all_records

    def get_body_measurements(self, start=None, end=None, limit=25, next_token=None):
        params={'limit':limit}
        if start:
            if isinstance(start, datetime):
                start = start.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['start'] = start
        if end:
            if isinstance(end, datetime):
                end = end.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            params['end'] = end
            
        if next_token:
            params['next_token'] = next_token
            
        return self.get('/body_measurement', params=params)