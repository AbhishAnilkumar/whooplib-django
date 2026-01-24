import secrets
from urllib.parse import urlencode

from django.shortcuts import redirect
from django.views import View
from django.http import HttpResponse, HttpResponseBadRequest
from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin

from .auth import get_client_credentials, exchange_code_for_tokens, create_whoop_user
from .exceptions import WhoopAuthenticationError, WhoopAPIError


class WhoopAuthView(LoginRequiredMixin, View):
    def get(self, request):
        try:
            client_id, _ = get_client_credentials()
        except WhoopAuthenticationError as e:
            return HttpResponseBadRequest(str(e))
        
        redirect_uri = getattr(settings, 'WHOOP_REDIRECT_URI', None)
        if not redirect_uri:
            return HttpResponseBadRequest(
                'WHOOP_REDIRECT_URI must be set in Django settings'
            )
        
        state = secrets.token_urlsafe(16)
        request.session['whoop_oauth_state'] = state
        
        params = {
            'client_id': client_id,
            'redirect_uri': redirect_uri,
            'response_type': 'code',
            'scope': 'offline read:recovery read:cycles read:sleep read:workout read:profile read:body_measurement',
            'state': state
        }
        
        auth_url = f"https://api.prod.whoop.com/oauth/oauth2/auth?{urlencode(params)}"
        
        return redirect(auth_url)


class WhoopCallbackView(LoginRequiredMixin, View):
    
    success_url_name = 'whoop_success'  
    
    def get(self, request):
        code = request.GET.get('code')
        state = request.GET.get('state')
        error = request.GET.get('error')
        
        if error:
            error_description = request.GET.get('error_description', 'Unknown error')
            return HttpResponseBadRequest(
                f'Authorization failed: {error} - {error_description}'
            )
        
        if not code or not state:
            return HttpResponseBadRequest('Missing code or state parameter')
        
        expected_state = request.session.get('whoop_oauth_state')
        if state != expected_state:
            return HttpResponseBadRequest('Invalid state parameter - possible CSRF attack')
        
        request.session.pop('whoop_oauth_state', None)
        
        try:
            redirect_uri = getattr(settings, 'WHOOP_REDIRECT_URI')
            tokens = exchange_code_for_tokens(code, redirect_uri=redirect_uri)
            
            whoop_user = create_whoop_user(request.user, tokens)
            
            request.session['whoop_connect_success'] = True
            
            return redirect(self.success_url_name)
            
        except (WhoopAuthenticationError, WhoopAPIError) as e:
            return HttpResponseBadRequest(f'Failed to connect Whoop account: {str(e)}')


class WhoopDisconnectView(LoginRequiredMixin, View):

    success_url_name = 'whoop_disconnected' 
    
    def post(self, request):
        try:
            whoop_user = request.user.whoop_user
            whoop_user.delete()
            request.session['whoop_disconnect_success'] = True
            return redirect(self.success_url_name)
        except Exception:
            return redirect(self.success_url_name)