# whooplib-django 0.1.0

Unofficial Django integration for the Official Whoop API v2 endpoints.  
Sync sleep, recovery, workouts, and cycle data into your Django application.

---

## Features

- OAuth 2.0 authentication flow for Django web apps
- Automatic access token refresh
- Multi-user support
- Django models for Whoop data
- Management commands for data syncing
- Django admin integration

---

**Early-stage library**

> whooplib-django is currently in early development (v0.1).

> APIs, models, and migrations may change between releases until v1.0.

> Feedback and contributions are highly encouraged.

## Getting Started

### Whoop API Credentials

You need a **Whoop Client ID** and **Client Secret**.

1. Visit https://developer.whoop.com  
2. Create a developer application  
3. Copy the Client ID and Client Secret  

---

## Installation

```bash
pip install whooplib-django
```

## settings.py
```
INSTALLED_APPS = [
    # ...
    'whooplib_django',
]

WHOOP_CLIENT_ID = 'your_client_id'
WHOOP_CLIENT_SECRET = 'your_client_secret'
WHOOP_REDIRECT_URI = 'http://localhost:8000/whoop/callback/'
```
```
python manage.py migrate
```
## Models

The library provides Django models for Whoop data:

- **WhoopUser**
- **Cycle**
- **SleepRecord**
- **Recovery**
- **Workout**
- **BodyMeasurement**

---

## Django Admin

All models are registered in the Django admin:

### [Quick Start and Detailed Docs](https://github.com/AbhishAnilkumar/whooplib-django/blob/main/docs.md)

## License

Apache-2.0

---

## Contributing

Contributions are welcome via pull requests or issues.

---

## Support

For issues, questions, or contributions: https://github.com/AbhishAnilkumar/whooplib-django
