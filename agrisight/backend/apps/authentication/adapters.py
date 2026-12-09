from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.crypto import get_random_string
from django.utils.text import slugify
from urllib.parse import urlencode

User = get_user_model()

USERNAME_MAX_LENGTH = User._meta.get_field('username').max_length


def generate_unique_username(email):
    """
    Build a unique username from the e-mail local part.

    Login is e-mail based (ACCOUNT_USER_MODEL_USERNAME_FIELD = None), so allauth
    never fills ``username`` — but ``User.username`` is still a unique column.
    Leaving it blank saved the first sign-up as username='' and every later
    sign-up failed with an IntegrityError (500).
    """
    local_part = (email or '').split('@')[0]
    base = slugify(local_part).replace('-', '_')[: USERNAME_MAX_LENGTH - 7] or 'user'
    # all_objects includes soft-deleted users, which still hold their username.
    manager = getattr(User, 'all_objects', User._default_manager)
    candidate = base
    while manager.filter(username__iexact=candidate).exists():
        candidate = f"{base}_{get_random_string(6, 'abcdefghijklmnopqrstuvwxyz0123456789')}"
    return candidate


def frontend_url(path):
    """Absolute URL in the SPA (settings.FRONTEND_URL), e.g. '/verify-email/abc'."""
    return f"{settings.FRONTEND_URL.rstrip('/')}/{path.lstrip('/')}"


def frontend_password_reset_url(request, user, temp_key):
    """
    Link for password-reset e-mails. dj-rest-auth's default pointed at the
    backend route 'password_reset_confirm', a stub that returns an empty 204,
    so the link in the e-mail led nowhere. The SPA's /reset-password page
    reads uid and token from the query string.
    """
    from allauth.account.utils import user_pk_to_url_str
    query = urlencode({'uid': user_pk_to_url_str(user), 'token': temp_key})
    return frontend_url(f'/reset-password?{query}')


def user_display(user):
    """Name used in allauth e-mails ("Hello <name>")."""
    return user.get_full_name() or user.email


def ensure_username(user):
    if not getattr(user, 'username', None):
        user.username = generate_unique_username(user.email)
    return user


class CustomAccountAdapter(DefaultAccountAdapter):
    """
    Custom account adapter for allauth.
    """
    
    def is_open_for_signup(self, request):
        """
        Allow signup for all users.
        """
        return True
    
    def save_user(self, request, user, form, commit=True):
        """
        Save user with custom fields from registration form.
        """
        user = super().save_user(request, user, form, commit=False)
        ensure_username(user)
        
        # Get custom fields from form if available
        if hasattr(form, 'cleaned_data'):
            user.user_type = form.cleaned_data.get('user_type', '')
            user.phone_number = form.cleaned_data.get('phone_number', '')
        
        if commit:
            user.save()
        return user
    
    def get_email_confirmation_url(self, request, emailconfirmation):
        """
        Send users to the SPA's /verify-email/<key> page, which confirms via
        /api/auth/registration/verify-email/. The default pointed at the
        backend's /accounts/confirm-email/ HTML view instead of the app.
        """
        return frontend_url(f'/verify-email/{emailconfirmation.key}')

    def send_confirmation_mail(self, request, emailconfirmation, signup):
        """
        Send email confirmation with custom template.
        """
        # Use the default implementation for now
        # Can be customized later with custom email templates
        super().send_confirmation_mail(request, emailconfirmation, signup)


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Custom social account adapter for allauth.
    """
    
    def is_open_for_signup(self, request, sociallogin):
        """
        Allow social signup for all providers.
        """
        return True
    
    def populate_user(self, request, sociallogin, data):
        """
        Populate user fields from social account data.
        """
        user = super().populate_user(request, sociallogin, data)
        ensure_username(user)
        
        # Set default user type for social signups
        if not hasattr(user, 'user_type') or not user.user_type:
            user.user_type = 'researcher'  # Default type for social signups
        
        return user
    
    def save_user(self, request, sociallogin, form=None):
        """
        Save user from social login.
        """
        user = super().save_user(request, sociallogin, form)
        
        # Ensure user has a user_type
        if not user.user_type:
            user.user_type = 'researcher'
            user.save()
        
        return user
