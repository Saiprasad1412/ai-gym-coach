import unittest
from unittest.mock import Mock
from authlib.integrations.base_client import OAuthError
from streamlit.auth_util import AuthCache
from streamlit.web.server.oidc_mixin import TornadoOAuth
from services.auth.oauth_compat import install

class OAuthCompatibilityTest(unittest.TestCase):
    def test_callback_state_pkce_nonce_and_replay(self):
        install()
        oauth=TornadoOAuth(config={},cache=AuthCache())
        oauth.register('google')
        client=oauth.create_client('google')
        client._save_authorize_data(state='validState',redirect_uri='https://example.invalid/oauth2callback',code_verifier='verifier',nonce='nonce')
        client.fetch_access_token=Mock(return_value={'id_token':'synthetic'})
        client.parse_id_token=Mock(return_value={'sub':'test','email_verified':True})
        request=Mock()
        request.get_argument.side_effect=lambda key, default=None: {'code':'testCode','state':'wrongState'}.get(key,default)
        with self.assertRaises(OAuthError):client.authorize_access_token(request)
        client.fetch_access_token.assert_not_called()
        request.get_argument.side_effect=lambda key, default=None: {'code':'testCode','state':'validState'}.get(key,default)
        result=client.authorize_access_token(request)
        client.fetch_access_token.assert_called_once_with(code='testCode',state='validState',code_verifier='verifier',redirect_uri='https://example.invalid/oauth2callback')
        client.parse_id_token.assert_called_once_with({'id_token':'synthetic'},nonce='nonce',claims_options=None)
        self.assertTrue(result['userinfo']['email_verified'])
        with self.assertRaises(OAuthError):client.authorize_access_token(request)
        self.assertEqual(client.fetch_access_token.call_count,1)