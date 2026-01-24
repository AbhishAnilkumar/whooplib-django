import requests
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from .models import WhoopUser
from .client import WhoopClient
from .exceptions import WhoopAuthenticationError, WhoopAPIError


def get_client_credentials():
    client_id = getattr(settings, 'WHOOP_CLIENT_ID', None)
    client_secret = getattr(settings, 'WHOOP_CLIENT_SECRET', None)

    if not client_id or not client_secret:
        raise WhoopAuthenticationError(
            "WHOOP_CLIENT_ID and WHOOP_CLIENT_SECRET must be set in Django settings"
        )
    
    return client_id, client_secret


def exchange_code_for_tokens(code, redirect_uri=None):
    client_id, client_secret = get_client_credentials()

    if redirect_uri is None:
        redirect_uri = getattr(settings, 'WHOOP_REDIRECT_URI', None)

    if not redirect_uri:
        raise WhoopAuthenticationError(
            "WHOOP_REDIRECT_URI must be set in Django settings or passed explicitly"
        )
    
    token_url = "https://api.prod.whoop.com/oauth/oauth2/token"

    data = {
        'grant_type': 'authorization_code',
        'code': code,
        'client_id': client_id,
        'client_secret': client_secret,
        'redirect_uri': redirect_uri
    }
    
    try:
        response = requests.post(token_url, data=data, timeout=10)
        response.raise_for_status()
        tokens = response.json()
        
        return tokens
        
    except requests.exceptions.HTTPError as e:
        raise WhoopAPIError(f"Failed to exchange code for tokens: {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WhoopAPIError(f"Network error during token exchange: {e}")


def create_whoop_user(django_user, tokens, whoop_user_id=None):
    expires_in = tokens.get('expires_in', 3600)
    token_expires_at = timezone.now() + timedelta(seconds=expires_in)

    if not whoop_user_id:
        client = WhoopClient(
            access_token=tokens['access_token'],
            refresh_token=tokens['refresh_token']
        )
        try:
            profile = client.get_user_profile()
            whoop_user_id = profile.get('user_id', f'user_{django_user.id}')
        except Exception:
            whoop_user_id = f'user_{django_user.id}'

    whoop_user, created = WhoopUser.objects.update_or_create(
        user=django_user,
        defaults={
            'whoop_user_id': whoop_user_id,
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token'],
            'token_expires_at': token_expires_at,
        }
    )
    
    return whoop_user