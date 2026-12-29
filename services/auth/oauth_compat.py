"""Compatibility adapter for Streamlit 1.54 and Authlib 1.10.

Authlib 1.10 requires the server-created authorization state to be tagged
with its flow. Streamlit 1.54 saves the same state without this tag. Preserve
all callback validation, PKCE, nonce verification and single-use state.
Remove this adapter when Streamlit's upstream integration is upgraded.
"""

def install():
    from streamlit.web.server.oidc_mixin import TornadoOAuth, TornadoOAuth2App

    class AuthorizeFlowOAuth2App(TornadoOAuth2App):
        def _save_authorize_data(self, **kwargs):
            kwargs['flow'] = 'authorize'
            return super()._save_authorize_data(**kwargs)

    TornadoOAuth.oauth2_client_cls = AuthorizeFlowOAuth2App