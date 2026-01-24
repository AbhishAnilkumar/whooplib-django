from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from whooplib_django.services import sync_all_user_data, get_sync_summary
from whooplib_django.models import WhoopUser

User = get_user_model()

class Command(BaseCommand):
    #Sync Whoop datas for one or all users

    def add_arguments(self, parser):
        parser.add_argument(
            '--user',
            type=str,
            help='Username to sync (if not provided, syncs all users with Whoop accounts)'
        )
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days t sync(default:7)',
        )
        parser.add_argument(
            '-all',
            action='store_true',
            help='Sync all users with Whoop accounts',
        )

    def handle(self, *args, **options):
        username= options.get('user')
        days_back= options.get('days')
        sync_all = options.get('all')


        if username and sync_all:
            raise CommandError("Cannto use both --user and --all")
        
        if username:
            try:
                user= User.objects.get(username=username)
            except User.DoesNotExist:
                raise CommandError(f'User "{username}" does not exist')

            self.sync_user(user, days_back)

        elif sync_all:
            whoop_users = WhoopUser.objects.select_related('user').all()

            if not whoop_users.exists():
                self.stdout.write(self.style.WARNING('NO users with Whoop accounts found'))
                return
            
            self.stdout.write(f"Found {whoop_users.count()} users with Whoop accounts \n")

            for whoop_user in whoop_users:
                self.sync_user(whoop_user.user, days_back)
                self.stdout.write('')
        
        else:
            raise CommandError('Must specify either --user=<username> or --all')

    def sync_user(self, user, days_back):
        self.stdout.write(self.style.MIGRATE_HEADING(f'Syncing {user.username}...'))

        try:
            result = sync_all_user_data(user, days_back=days_back)

            self.stdout.write(self.style.SUCCESS(f' Synced {user.username}:'))
            self.stdout.write(f'  Created: {result["created"]}')
            self.stdout.write(f'  Updated: {result["updated"]}')
            
            if result['skipped']:
                self.stdout.write(self.style.WARNING(f'  Skipped: {result["skipped"]}'))
            
            for data_type, details in result['details'].items():
                if details['created'] or details['updated']:
                    self.stdout.write(
                        f'    {data_type.title()}: '
                        f'{details["created"]} created, {details["updated"]} updated'
                    )
            
            if result['errors']:
                self.stdout.write(self.style.ERROR(f'\n  Errors ({len(result["errors"])}):'))
                for error in result['errors'][:5]:  # Show first 5 errors
                    self.stdout.write(self.style.ERROR(f'    - {error}'))
                if len(result['errors']) > 5:
                    self.stdout.write(
                        self.style.WARNING(f'    ... and {len(result["errors"]) - 5} more')
                    )
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'✗ Failed to sync {user.username}: {e}'))
            raise