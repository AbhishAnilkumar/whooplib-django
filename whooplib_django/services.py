from datetime import datetime, timedelta
from django.utils import timezone
from django.db import transaction
import logging
from .client import WhoopClient
from .models import WhoopUser, SleepRecord, Recovery, Workout, Cycle, BodyMeasurement
from .exceptions import WhoopAPIError

logger = logging.getLogger(__name__)

def transform_cycle_record(api_record, whoop_user):
    score = api_record.get('score', {})
    
    start_time = api_record['start'].replace('Z', '+00:00')
    end_str = api_record.get('end')
    end_time = end_str.replace('Z', '+00:00') if end_str else None
    
    return {
        'whoop_user': whoop_user,
        'cycle_id': api_record['id'],
        'start_time': datetime.fromisoformat(start_time),  # ← Changed
        'end_time': datetime.fromisoformat(end_time) if end_time else None,  # ← Changed
        'recovery_score': None,
        'sleep_performance_percentage': None,
        'strain': score.get('strain'),
    }


def transform_sleep_record(api_record, whoop_user, cycle=None):
    score = api_record.get('score', {})
    stages = score.get('stage_summary', {})
    sleep_needed = score.get('sleep_needed', {})
    
    return {
        'whoop_user': whoop_user,
        'sleep_id': api_record['id'],
        'cycle': cycle,
        'start_time': datetime.fromisoformat(api_record['start'].replace('Z', '+00:00')), 
        'end_time': datetime.fromisoformat(api_record['end'].replace('Z', '+00:00')), 
        'timezone_offset': api_record.get('timezone_offset', '+00:00'),
        'score': score.get('sleep_performance_percentage'),
        'total_sleep_duration_ms': stages.get('total_in_bed_time_milli', 0) - stages.get('total_awake_time_milli', 0),
        'total_in_bed_duration_ms': stages.get('total_in_bed_time_milli', 0),
        'light_sleep_duration_ms': stages.get('total_light_sleep_time_milli'),
        'deep_sleep_duration_ms': stages.get('total_slow_wave_sleep_time_milli'),
        'rem_sleep_duration_ms': stages.get('total_rem_sleep_time_milli'),
        'awake_duration_ms': stages.get('total_awake_time_milli'),
        'sleep_efficiency_percentage': score.get('sleep_efficiency_percentage'),
        'respiratory_rate': score.get('respiratory_rate'),
        'disturbances': stages.get('disturbance_count'),
        'sleep_need_baseline_ms': sleep_needed.get('baseline_milli'),
        'sleep_need_debt_ms': sleep_needed.get('need_from_sleep_debt_milli'),
        'sleep_need_strain_ms': sleep_needed.get('need_from_recent_strain_milli'),
        'sleep_need_total_ms': (
            sleep_needed.get('baseline_milli', 0) +
            sleep_needed.get('need_from_sleep_debt_milli', 0) +
            sleep_needed.get('need_from_recent_strain_milli', 0)
        ),
        'is_nap': api_record.get('nap', False),
    }


def transform_recovery_record(api_record, whoop_user, cycle=None, sleep_record=None):
    score = api_record.get('score', {})
    
    return {
        'whoop_user': whoop_user,
        'recovery_id': api_record['cycle_id'],
        'cycle': cycle,
        'sleep_record': sleep_record,
        'created_at_whoop': datetime.fromisoformat(api_record['created_at'].replace('Z', '+00:00')), 
        'score': score.get('recovery_score'),
        'hrv_rmssd_ms': score.get('hrv_rmssd_milli'),
        'resting_heart_rate_bpm': score.get('resting_heart_rate'),
        'spo2_percentage': score.get('spo2_percentage'),
        'skin_temp_celsius': score.get('skin_temp_celsius'),
        'respiratory_rate_rpm': score.get('respiratory_rate'),
    }


def transform_workout_record(api_record, whoop_user, cycle=None):
    score = api_record.get('score', {})
    zone_duration = score.get('zone_duration', {})
    
    kilojoules = score.get('kilojoule', 0)
    calories = kilojoules * 0.239 if kilojoules else None
    
    return {
        'whoop_user': whoop_user,
        'workout_id': api_record['id'],
        'cycle': cycle,
        'start_time': datetime.fromisoformat(api_record['start'].replace('Z', '+00:00')),  
        'end_time': datetime.fromisoformat(api_record['end'].replace('Z', '+00:00')),  
        'timezone_offset': api_record.get('timezone_offset', '+00:00'),
        'sport_name': api_record.get('sport_name', 'Unknown'),
        'sport_id': api_record.get('sport_id'),
        'strain': score.get('strain'),
        'average_heart_rate_bpm': score.get('average_heart_rate'),
        'max_heart_rate_bpm': score.get('max_heart_rate'),
        'kilojoules': kilojoules,
        'calories': calories,
        'distance_meters': score.get('distance_meter'),
        'altitude_gain_meters': score.get('altitude_gain_meter'),
        'altitude_change_meters': score.get('altitude_change_meter'),
        'zone_zero_ms': zone_duration.get('zone_zero_milli'),
        'zone_one_ms': zone_duration.get('zone_one_milli'),
        'zone_two_ms': zone_duration.get('zone_two_milli'),
        'zone_three_ms': zone_duration.get('zone_three_milli'),
        'zone_four_ms': zone_duration.get('zone_four_milli'),
        'zone_five_ms': zone_duration.get('zone_five_milli'),
    }

def sync_user_cycles(user, days_back=7):
    try:
        whoop_user = user.whoop_user
    except WhoopUser.DoesNotExist:
        logger.error(f"User {user.username} has no WhoopUser")
        return {
            'created': 0,
            'updated': 0,
            'skipped': 0,
            'errors': ['User is not connected to Whoop']
        }

    client = WhoopClient.from_whoop_user(whoop_user)

    end = timezone.now()
    start = end - timedelta(days = days_back)

    result = {
        'created':0,
        'updated':0,
        'skipped':0,
        'errors': []
    }

    try:
        api_records = client.get_all_cycles(start= start, end= end)

        for api_record in api_records:
            try:
                cycle_data = transform_cycle_record(api_record, whoop_user)

                cycle, created = Cycle.objects.update_or_create(
                    cycle_id=cycle_data['cycle_id'],
                    defaults=cycle_data
                )

                if created:
                    result['created'] += 1
                    logger.info(f"Created cycle {cycle.cycle_id}")
                else:
                    result['updated'] += 1
                    logger.info(f"Updated cycle {cycle.cycle_id}")

            except Exception as e:
                logger.error(f"Error processing cycle {api_record.get('id')}: {e}")
                result['errors'].append(f"Cycle {api_record.get('id')}: {str(e)}")
                result['skipped'] += 1

    except WhoopAPIError as e:
        logger.error(f"API error syncing cycles for {user.username}: {e}")
        result['errors'].append(f"API Error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error syncing cycles for {user.username}: {e}")
        result['errors'].append(f"Unexpected Error: {str(e)}")

    return result

def sync_user_sleep(user, days_back= 7):
    try:
        whoop_user = user.whoop_user
    except WhoopUser.DoesNotExist:
        return {
            'created': 0,
            'updated': 0,
            'skipped': 0,
            'errors': ['User is not connected to Whoop']
        }
    
    client = WhoopClient.from_whoop_user(whoop_user)
    
    end = timezone.now()
    start = end - timedelta(days=days_back)
    
    result = {
        'created': 0,
        'updated': 0,
        'skipped': 0,
        'errors': []
    }
    
    try:
        api_records = client.get_all_sleep(start=start, end=end)
        
        for api_record in api_records:
            try:
                cycle = None
                cycle_id = api_record.get('cycle_id')
                if cycle_id:
                    try:
                        cycle = Cycle.objects.get(cycle_id=cycle_id)
                    except Cycle.DoesNotExist:
                        pass
                
                sleep_data = transform_sleep_record(api_record, whoop_user, cycle)
                
                sleep_record, created = SleepRecord.objects.update_or_create(
                    sleep_id=sleep_data['sleep_id'],
                    defaults=sleep_data
                )
                
                if created:
                    result['created'] += 1
                    logger.info(f"Created sleep {sleep_record.sleep_id}")
                else:
                    result['updated'] += 1
                    logger.info(f"Updated sleep {sleep_record.sleep_id}")
                    
            except Exception as e:
                logger.error(f"Error processing sleep {api_record.get('id')}: {e}")
                result['errors'].append(f"Sleep {api_record.get('id')}: {str(e)}")
                result['skipped'] += 1
                
    except WhoopAPIError as e:
        logger.error(f"API error syncing sleep for {user.username}: {e}")
        result['errors'].append(f"API Error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error syncing sleep for {user.username}: {e}")
        result['errors'].append(f"Unexpected Error: {str(e)}")
    
    return result

def sync_user_recovery(user, days_back=7):

    try:
        whoop_user = user.whoop_user
    except WhoopUser.DoesNotExist:
        return {
            'created': 0,
            'updated': 0,
            'skipped': 0,
            'errors': ['User is not connected to Whoop']
        }
    
    client = WhoopClient.from_whoop_user(whoop_user)
    
    end = timezone.now()
    start = end - timedelta(days=days_back)
    
    result = {
        'created': 0,
        'updated': 0,
        'skipped': 0,
        'errors': []
    }
    
    try:
        api_records = client.get_all_recovery(start=start, end=end)
        
        for api_record in api_records:
            try:
                cycle = None
                sleep_record = None
                
                cycle_id = api_record.get('cycle_id')
                if cycle_id:
                    try:
                        cycle = Cycle.objects.get(cycle_id=cycle_id)
                    except Cycle.DoesNotExist:
                        pass
                
                sleep_id = api_record.get('sleep_id')
                if sleep_id:
                    try:
                        sleep_record = SleepRecord.objects.get(sleep_id=sleep_id)
                    except SleepRecord.DoesNotExist:
                        pass
                
                recovery_data = transform_recovery_record(api_record, whoop_user, cycle, sleep_record)
                
                recovery, created = Recovery.objects.update_or_create(
                    recovery_id=recovery_data['recovery_id'],
                    defaults=recovery_data
                )
                
                if created:
                    result['created'] += 1
                    logger.info(f"Created recovery {recovery.recovery_id}")
                else:
                    result['updated'] += 1
                    logger.info(f"Updated recovery {recovery.recovery_id}")
                    
            except Exception as e:
                logger.error(f"Error processing recovery {api_record.get('cycle_id')}: {e}")
                result['errors'].append(f"Recovery {api_record.get('cycle_id')}: {str(e)}")
                result['skipped'] += 1
                
    except WhoopAPIError as e:
        logger.error(f"API error syncing recovery for {user.username}: {e}")
        result['errors'].append(f"API Error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error syncing recovery for {user.username}: {e}")
        result['errors'].append(f"Unexpected Error: {str(e)}")
    
    return result

def sync_user_workouts(user, days_back=7):
    try:
        whoop_user = user.whoop_user
    except WhoopUser.DoesNotExist:
        return {
            'created': 0,
            'updated': 0,
            'skipped': 0,
            'errors': ['User is not connected to Whoop']
        }
    
    client = WhoopClient.from_whoop_user(whoop_user)
    
    end = timezone.now()
    start = end - timedelta(days=days_back)
    
    result = {
        'created': 0,
        'updated': 0,
        'skipped': 0,
        'errors': []
    }
    
    try:
        api_records = client.get_all_workouts(start=start, end=end)
        
        for api_record in api_records:
            try:
                # Try to find related cycle
                cycle = None
                cycle_id = api_record.get('cycle_id')
                if cycle_id:
                    try:
                        cycle = Cycle.objects.get(cycle_id=cycle_id)
                    except Cycle.DoesNotExist:
                        pass
                
                workout_data = transform_workout_record(api_record, whoop_user, cycle)
                
                workout, created = Workout.objects.update_or_create(
                    workout_id=workout_data['workout_id'],
                    defaults=workout_data
                )
                
                if created:
                    result['created'] += 1
                    logger.info(f"Created workout {workout.workout_id}")
                else:
                    result['updated'] += 1
                    logger.info(f"Updated workout {workout.workout_id}")
                    
            except Exception as e:
                logger.error(f"Error processing workout {api_record.get('id')}: {e}")
                result['errors'].append(f"Workout {api_record.get('id')}: {str(e)}")
                result['skipped'] += 1
                
    except WhoopAPIError as e:
        logger.error(f"API error syncing workouts for {user.username}: {e}")
        result['errors'].append(f"API Error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error syncing workouts for {user.username}: {e}")
        result['errors'].append(f"Unexpected Error: {str(e)}")
    
    return result

def sync_all_user_data(user, days_back=7):
    logger.info(f"Starting full sync for {user.username}")

    results = {
        'cycles': sync_user_cycles(user, days_back),
        'sleep': sync_user_sleep(user, days_back),
        'recovery': sync_user_recovery(user, days_back),
        'workouts': sync_user_workouts(user, days_back),
    }

    total = {
        'created': sum(r['created'] for r in results.values()),
        'updated': sum(r['updated'] for r in results.values()),
        'skipped': sum(r['skipped'] for r in results.values()),
        'errors': [],
        'details': results
    }

    for data_type, result in results.items():
        for error in result['errors']:
            total['errors'].append(f"{data_type}: {error}")
    
    logger.info(f"Completed sync for {user.username}: {total['created']} created, {total['updated']} updated")
    
    return total

def get_sync_summary(result):
    summary = f"Synced: {result['created']} created, {result['updated']} updated"

    if result['skipped']:
        summary += f", {result['skipped']} skipped"

    if result['errors']:
        summary += f"\n Errors: {len(result['errors'])}"
        for error in result['errors'][:3]:
            summary += f"\n - {error}"
        if len(result['errors']) > 3:
            summary += f"\n ... and {len(result['errors']) - 3} more"

    return summary