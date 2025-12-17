"""
Django settings for the Botanical Extraction Digital Twin.

This module loads configuration from environment variables for production use.
For development, copy env.example.txt to .env and customize as needed.

Quick start:
    1. Copy backend/env.example.txt to backend/.env
    2. Update values as needed
    3. Run: python manage.py runserver
"""

import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# =============================================================================
# SECURITY SETTINGS
# =============================================================================

# SECURITY WARNING: keep the secret key used in production secret!
# Override via SECRET_KEY environment variable in production
SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here-replace-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DEBUG', 'True').lower() in ('true', '1', 'yes')

# Parse ALLOWED_HOSTS from comma-separated env var
ALLOWED_HOSTS = os.environ.get(
    'ALLOWED_HOSTS', 
    'localhost,127.0.0.1,backend'
).split(',')


# =============================================================================
# APPLICATION DEFINITION
# =============================================================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'digital_twin',
    'qt_web',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'qt_web.middleware.RequestLoggingMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'qt_web.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'qt_web.wsgi.application'


# =============================================================================
# DATABASE CONFIGURATION
# =============================================================================

# Support both SQLite (default) and PostgreSQL via environment variables
DATABASE_ENGINE = os.environ.get('DATABASE_ENGINE', 'django.db.backends.sqlite3')

if DATABASE_ENGINE == 'django.db.backends.sqlite3':
    # SQLite (default for development)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / os.environ.get('DATABASE_NAME', 'backend.db.sqlite3'),
        }
    }
else:
    # PostgreSQL or other database
    DATABASES = {
        'default': {
            'ENGINE': DATABASE_ENGINE,
            'NAME': os.environ.get('DATABASE_NAME', 'digital_twin'),
            'USER': os.environ.get('DATABASE_USER', ''),
            'PASSWORD': os.environ.get('DATABASE_PASSWORD', ''),
            'HOST': os.environ.get('DATABASE_HOST', 'localhost'),
            'PORT': os.environ.get('DATABASE_PORT', '5432'),
        }
    }


# =============================================================================
# PASSWORD VALIDATION
# =============================================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# =============================================================================
# INTERNATIONALIZATION
# =============================================================================

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_L10N = True
USE_TZ = True


# =============================================================================
# STATIC FILES
# =============================================================================

STATIC_URL = '/static/'


# =============================================================================
# DEFAULT PRIMARY KEY FIELD TYPE
# =============================================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# =============================================================================
# CORS CONFIGURATION
# =============================================================================

# Parse CORS_ALLOWED_ORIGINS from comma-separated env var
_cors_origins = os.environ.get('CORS_ALLOWED_ORIGINS', 'http://localhost:3000,http://127.0.0.1:3000')
CORS_ALLOWED_ORIGINS = [origin.strip() for origin in _cors_origins.split(',') if origin.strip()]

CORS_ALLOW_CREDENTIALS = True

# Allow all origins in development (not recommended for production)
CORS_ALLOW_ALL_ORIGINS = os.environ.get('CORS_ALLOW_ALL_ORIGINS', 'True').lower() in ('true', '1', 'yes')

CORS_URLS_REGEX = r'^/api/.*$'

CORS_ALLOW_METHODS = [
    'GET',
    'POST',
    'OPTIONS'
]

CORS_ALLOW_HEADERS = [
    'Content-Type',
    'X-CSRFToken',
]


# =============================================================================
# CSRF CONFIGURATION
# =============================================================================

CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = False  # False to allow JavaScript access
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS.copy()
CSRF_USE_SESSIONS = False
CSRF_COOKIE_NAME = 'csrftoken'


# =============================================================================
# SESSION CONFIGURATION
# =============================================================================

SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_HTTPONLY = True

# Important for axios withCredentials
CSRF_COOKIE_SECURE = not DEBUG  # True in production with HTTPS

# For Django 4.0+
CSRF_COOKIE_DOMAIN = None


# =============================================================================
# DJANGO REST FRAMEWORK
# =============================================================================

REST_FRAMEWORK = {
    'EXCEPTION_HANDLER': 'rest_framework.views.exception_handler',
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    )
}

# Show browsable API in development
if DEBUG:
    REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = (
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    )


# =============================================================================
# THERMODYNAMIC MODEL SETTINGS (OPTIONAL)
# =============================================================================

# These are loaded by the coefficients.py module automatically via os.environ.
# They are documented here for reference. See env.example.txt for full list.
#
# Example overrides (uncomment and modify as needed):
# os.environ.setdefault('PR_OMEGA_A', '0.45724')
# os.environ.setdefault('PR_OMEGA_B', '0.07780')
# os.environ.setdefault('SOLUBILITY_BASE', '300.0')
# os.environ.setdefault('SOLUBILITY_T_PEAK', '253.15')

# Enable thermodynamic debug logging
THERMO_DEBUG = os.environ.get('THERMO_DEBUG', 'False').lower() in ('true', '1', 'yes')

if THERMO_DEBUG:
    # Print current coefficients on startup
    try:
        from digital_twin.calculations.coefficients import print_coefficients
        print_coefficients()
    except ImportError:
        pass
