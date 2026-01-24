# whooplib-django

Unofficial Django integration for the Whoop API. Sync your Whoop fitness data (sleep, recovery, workouts, cycles) to your Django application.
Features

Complete OAuth 2.0 authentication flow for web applications
Automatic token refresh
Sync sleep, recovery, workout, and cycle data from Whoop API
Django models for all Whoop data types
Management commands for easy data syncing
Django admin integration for viewing all user data
Retry logic and error handling
Pagination support for large datasets
Multi-user support with isolated data per user

## What You Can Build With This Library

-Fitness Applications: Build apps that track and analyze Whoop data for your users

-Team Management: Coaches can monitor multiple athletes' recovery and performance

-Health Dashboards: Create personalized dashboards showing sleep, recovery, and workout trends

-Analytics Platforms: Aggregate and analyze fitness data across multiple users

-Integration Tools: Connect Whoop data with other fitness or health platforms

-Research Applications: Collect and study sleep and recovery patterns

--vPersonal Training Apps: Help trainers monitor client progress and recovery

-Corporate Wellness: Track employee fitness metrics for wellness programs

## Installation
```
pip install whooplib-django
```
Add to your Django settings:
python# settings.py
```
INSTALLED_APPS = [
    # ... other apps
    'whooplib_django',
]
```
# Whoop API Configuration
```
WHOOP_CLIENT_ID = ''
WHOOP_CLIENT_SECRET = ''
WHOOP_REDIRECT_URI = 'http://localhost:8000/whoop/callback/'
```
Run migrations:
```
python manage.py migrate
```
## Getting Whoop API Credentials

Go to https://developer.whoop.com & create a developer account.

Register a new application & set redirect URI to match your WHOOP_REDIRECT_URI setting

Copy your Client ID and Client Secret to your Django settings

## Quick Start setup 

### Setup URLs

Add whooplib-django URLs to  project:

python# test_project/urls.py
```
from django.urls import path, include

urlpatterns = [
    # ... other URLs
    path('whoop/', include('whooplib_django.urls')),
]
```
Create Success/Error Views
python# test_project/demo/views.py
```
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def whoop_dashboard(request):
    return render(request, 'whoop_dashboard.html')

@login_required
def whoop_success(request):
    return render(request, 'whoop_success.html')

@login_required
def whoop_disconnected(request):
    return render(request, 'whoop_disconnected.html')
```

Add to your URLs:
python# test_project/demo/urls.py
```
from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.whoop_dashboard, name='dashboard'),
    path('success/', views.whoop_success, name='whoop_success'),
    path('disconnected/', views.whoop_disconnected, name='whoop_disconnected'),
]
```
Create a Connect/Disconnect Template
html<!-- whoop_dashboard.html -->
```

<!DOCTYPE html>
<html>
<head>
    <title>Whoop Integration</title>
</head>
<body>
    <h1>Whoop Integration</h1>
    
    {% if user.whoop_user %}
        <p>Connected to Whoop!</p>
        <p>Whoop User ID: {{ user.whoop_user.whoop_user_id }}</p>
        <p>Token expires: {{ user.whoop_user.token_expires_at }}</p>
        
        <form method="post" action="{% url 'whooplib_django:disconnect' %}">
            {% csrf_token %}
            <button type="submit">Disconnect Whoop</button>
        </form>
    {% else %}
        <p>No Whoop account connected.</p>
        <a href="{% url 'whooplib_django:connect' %}">
            <button>Connect Whoop Account</button>
        </a>
    {% endif %}
</body>
</html>
```
## User Flow

1) User clicks "Connect Whoop" button (First time setup)

2) User is redirected to Whoop authorization page

3) User authorizes your application

4) Whoop redirects back to your callback URL

5) Tokens are exchanged and saved to database

6) User is redirected to your success page

7) Start syncing data using management commands or services

## Syncing Whoop Data

Using Management Commands

Sync data for a specific user:
```
python manage.py sync_whoop_data --user=john --days=7
```
Sync data for all users with Whoop accounts:

```
python manage.py sync_whoop_data --all --days=30
```

Using Python
```
from whooplib_django.services import sync_all_user_data

user = User.objects.get(username='john')
result = sync_all_user_data(user, days_back=7)

print(f"Created: {result['created']}")
print(f"Updated: {result['updated']}")
print(f"Errors: {result['errors']}")
```
Sync specific data types:
```
from whooplib_django.services import (
    sync_user_sleep,
    sync_user_recovery,
    sync_user_workouts,
    sync_user_cycles
)

sleep_result = sync_user_sleep(user, days_back=30)

recovery_result = sync_user_recovery(user, days_back=30)

workout_result = sync_user_workouts(user, days_back=30)

cycle_result = sync_user_cycles(user, days_back=30)
```
Querying Synced Data
Once data is synced, you can query it using Django ORM:
```
from whooplib_django.models import SleepRecord, Recovery, Workout, Cycle

sleep_records = SleepRecord.objects.filter(
    whoop_user__user=user
).order_by('-start_time')[:7]

for sleep in sleep_records:
    print(f"Sleep: {sleep.total_sleep_hours:.1f} hours, Score: {sleep.score}")

recovery = Recovery.objects.filter(
    whoop_user__user=user
).latest('created_at_whoop')

print(f"Recovery Score: {recovery.score}")
print(f"HRV: {recovery.hrv_rmssd_ms} ms")
print(f"Resting HR: {recovery.resting_heart_rate_bpm} bpm")

workouts = Workout.objects.filter(
    whoop_user__user=user,
    sport_name='Running'
).order_by('-start_time')

    print(f"Run: {workout.strain} strain, {workout.calories} calories")

cycles = Cycle.objects.filter(
    whoop_user__user=user
).order_by('-start_time')[:30]
```
# Calculate average strain
```
from django.db.models import Avg
avg_strain = cycles.aggregate(Avg('strain'))
print(f"Average Strain: {avg_strain['strain__avg']:.2f}")
```

## Available Models

### WhoopUser
Stores OAuth tokens and links Django user to Whoop account.

Fields:
- `user` - OneToOne relationship to Django User
- `whoop_user_id` - Unique Whoop user identifier
- `access_token` - OAuth access token
- `refresh_token` - OAuth refresh token
- `token_expires_at` - Token expiration datetime

### Cycle
Physiological cycles (typically 24-hour periods).

Fields:
- `cycle_id` - Unique Whoop cycle identifier
- `start_time` - Cycle start datetime
- `end_time` - Cycle end datetime
- `strain` - Daily strain score
- `recovery_score` - Recovery score for this cycle
- `sleep_performance_percentage` - Sleep performance percentage

### SleepRecord
Sleep sessions with detailed stage information.

Fields:
- `sleep_id` - Unique sleep identifier
- `start_time` - Sleep start datetime
- `end_time` - Sleep end datetime
- `score` - Sleep performance score (0-100)
- `total_sleep_duration_ms` - Total sleep time in milliseconds
- `light_sleep_duration_ms` - Light sleep duration
- `deep_sleep_duration_ms` - Deep/slow-wave sleep duration
- `rem_sleep_duration_ms` - REM sleep duration
- `awake_duration_ms` - Time awake during sleep
- `sleep_efficiency_percentage` - Sleep efficiency score
- `respiratory_rate` - Breaths per minute
- `disturbances` - Number of disturbances
- `is_nap` - Whether this was a nap

### Recovery
Daily recovery metrics.

Fields:
- `recovery_id` - Unique recovery identifier
- `score` - Recovery score (0-100)
- `hrv_rmssd_ms` - Heart rate variability in milliseconds
- `resting_heart_rate_bpm` - Resting heart rate
- `spo2_percentage` - Blood oxygen saturation
- `skin_temp_celsius` - Skin temperature
- `respiratory_rate_rpm` - Respiratory rate

### Workout
Exercise activities with performance metrics.

Fields:
- `workout_id` - Unique workout identifier
- `sport_name` - Type of sport/activity
- `start_time` - Workout start datetime
- `end_time` - Workout end datetime
- `strain` - Workout strain score
- `average_heart_rate_bpm` - Average heart rate
- `max_heart_rate_bpm` - Maximum heart rate
- `calories` - Calories burned
- `distance_meters` - Distance covered
- `zone_one_ms` through `zone_five_ms` - Time in each heart rate zone

### BodyMeasurement
Height, weight, and other body measurements.

Fields:
- `height_meters` - Height in meters
- `weight_kg` - Weight in kilograms
- `max_heart_rate_bpm` - Maximum heart rate
- `measured_at` - Measurement datetime

## Django Admin

All models are registered with Django admin

- View all connected users and their Whoop accounts
- Browse all synced data (sleep, recovery, workouts, cycles)
- Search and filter data by user, date, sport, etc.
- Monitor token expiration status
- Delete user connections if needed

Access admin at:
```
http://localhost:8000/admin/whooplib_django/
```

-Use the WhoopClient directly for custom API interactions:
```
from whooplib_django import WhoopClient
from whooplib_django.models import WhoopUser

whoop_user = WhoopUser.objects.get(user=request.user)
client = WhoopClient.from_whoop_user(whoop_user)

# use custom date range
from datetime import datetime, timedelta
end_date = datetime.now()
start_date = end_date - timedelta(days=30)

sleep_data = client.get_sleep(start=start_date, end=end_date)

all_workouts = client.get_all_workouts(start=start_date, end=end_date)

client.refresh_token()
```

## Custom Sync Schedules

Set up periodic syncing with Django-celery-beat or similar:
python# tasks.py
```
from celery import shared_task
from django.contrib.auth import get_user_model
from whooplib_django.services import sync_all_user_data
from whooplib_django.models import WhoopUser

User = get_user_model()

@shared_task
def sync_all_whoop_users():
    """Sync all users' Whoop data daily."""
    whoop_users = WhoopUser.objects.select_related('user').all()
    
    for whoop_user in whoop_users:
        try:
            sync_all_user_data(whoop_user.user, days_back=2)
        except Exception as e:
            # Log error and continue with next user
            print(f"Failed to sync {whoop_user.user.username}: {e}")
```

Building Analytics
Example: Calculate sleep trends for 30 days
```
from whooplib_django.models import SleepRecord
from django.db.models import Avg, Count
from datetime import datetime, timedelta

thirty_days_ago = datetime.now() - timedelta(days=30)

sleep_stats = SleepRecord.objects.filter(
    whoop_user__user=user,
    start_time__gte=thirty_days_ago,
    is_nap=False
).aggregate(
    avg_score=Avg('score'),
    avg_hours=Avg('total_sleep_duration_ms') / 3600000,
    total_sleeps=Count('id')
)

print(f"Average Sleep Score: {sleep_stats['avg_score']:.1f}")
print(f"Average Sleep Duration: {sleep_stats['avg_hours']:.1f} hours")
print(f"Number of Nights: {sleep_stats['total_sleeps']}")
```
Example: Weekly recovery report
```
from whooplib_django.models import Recovery
from django.db.models import Avg

recoveries = Recovery.objects.filter(
    whoop_user__user=user,
    created_at_whoop__gte=datetime.now() - timedelta(days=7)
)

weekly_avg = recoveries.aggregate(
    avg_recovery=Avg('score'),
    avg_hrv=Avg('hrv_rmssd_ms'),
    avg_rhr=Avg('resting_heart_rate_bpm')
)

print(f"Weekly Recovery: {weekly_avg['avg_recovery']:.1f}%")
print(f"Average HRV: {weekly_avg['avg_hrv']:.1f} ms")
print(f"Average RHR: {weekly_avg['avg_rhr']:.1f} bpm")
```

Multi-User Applications

The library is made for multi-user applications where each Django user can connect their own Whoop account:

Each Django user can connect one Whoop account
Data is isolated per user
Admins can view all users' data in Django admin
Suitable for team fitness apps, coaching platforms, or corporate wellness programs

Example: Team dashboard showing all athletes
```
from django.contrib.auth.models import User
from whooplib_django.models import Recovery

# Get all users in a team (example using groups)
team = Group.objects.get(name='Basketball Team')
team_users = team.user_set.all()

# Get latest recovery for each team member
team_recovery = []
for user in team_users:
    try:
        recovery = Recovery.objects.filter(
            whoop_user__user=user
        ).latest('created_at_whoop')
        
        team_recovery.append({
            'name': user.get_full_name(),
            'recovery_score': recovery.score,
            'hrv': recovery.hrv_rmssd_ms
        })
    except Recovery.DoesNotExist:
        pass

# Sort by recovery score
team_recovery.sort(key=lambda x: x['recovery_score'], reverse=True)
```

## Requirements

Python 3.8+

Django 4.0+

requests 2.28+

Configuration Options
All settings with their defaults:
python# settings.py

WHOOP_CLIENT_ID = ''

WHOOP_CLIENT_SECRET = ''

WHOOP_REDIRECT_URI = 'http://localhost:8000/whoop/callback/'

This is an unofficial library and is not affiliated with Whoop
Whoop API access requires an active Whoop membership
Rate limits apply as per Whoop's API documentation
Historical data availability depends on Whoop subscription tier
Token refresh happens automatically but requires valid refresh tokens

## Troubleshooting

### "No Whoop account connected" after OAuth flow
Make sure:

WHOOP_REDIRECT_URI exactly matches what's in Whoop Developer Dashboard
You're logged in as the user who connected the account
The WhoopUser was created successfully (check Django admin)

### Token expired errors
The library automatically refreshes tokens. If you see errors:

Check that WHOOP_CLIENT_ID and WHOOP_CLIENT_SECRET are correct
Verify the refresh token hasn't been revoked
Try reconnecting the Whoop account

### Sync returns no data

Verify the user has data for the requested date range
Check that the Whoop membership is active
Ensure the user authorized all required scopes
Try syncing a longer time period (e.g., 30 days)

### Security Considerations

Store WHOOP_CLIENT_SECRET in environment variables
Use HTTPS in production for WHOOP_REDIRECT_URI
Tokens are stored in the database - ensure your database is secure
Consider encrypting token fields for additional security
Regularly rotate refresh tokens for high-security applications

## Disclaimer
This library is not officially associated with Whoop. It is an independent integration using Whoop's public API. Use at your own risk. 

#### Always refer to [Whoop's official API documentation](https://developer.whoop.com/docs/introduction/) and terms of service.

## License
Apache-2.0

### Contributing
Contributions are welcome. Please open an issue or submit a pull request on GitHub.

### Support
For issues, questions, or contributions:
https://github.com/AbhishAnilkumar/whooplib-django

###Changelog
0.1.0 (2026-01-18)
Initial release with OAuth authentication, data syncing, and Django admin integration.