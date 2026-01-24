from django.contrib import admin
from .models import WhoopUser, Cycle, SleepRecord, Recovery, Workout, BodyMeasurement


@admin.register(WhoopUser)
class WhoopUserAdmin(admin.ModelAdmin):
    list_display = ['user', 'whoop_user_id', 'token_expires_at', 'created_at']
    search_fields = ['user__username', 'whoop_user_id']
    readonly_fields = ['created_at', 'updated_at']
    list_filter = ['created_at']


@admin.register(Cycle)
class CycleAdmin(admin.ModelAdmin):
    list_display = ['cycle_id', 'whoop_user', 'start_time', 'strain', 'recovery_score']
    list_filter = ['start_time', 'whoop_user']
    search_fields = ['cycle_id', 'whoop_user__user__username']
    date_hierarchy = 'start_time'
    readonly_fields = ['created_at', 'updated_at']


@admin.register(SleepRecord)
class SleepRecordAdmin(admin.ModelAdmin):
    list_display = ['sleep_id', 'whoop_user', 'start_time', 'score', 'total_sleep_hours', 'is_nap']
    list_filter = ['is_nap', 'start_time', 'whoop_user']
    search_fields = ['sleep_id', 'whoop_user__user__username']
    date_hierarchy = 'start_time'
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Recovery)
class RecoveryAdmin(admin.ModelAdmin):
    list_display = ['recovery_id', 'whoop_user', 'score', 'hrv_rmssd_ms', 'resting_heart_rate_bpm', 'created_at_whoop']
    list_filter = ['created_at_whoop', 'whoop_user']
    search_fields = ['recovery_id', 'whoop_user__user__username']
    date_hierarchy = 'created_at_whoop'
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = ['workout_id', 'whoop_user', 'sport_name', 'start_time', 'strain', 'calories']
    list_filter = ['sport_name', 'start_time', 'whoop_user']
    search_fields = ['workout_id', 'whoop_user__user__username', 'sport_name']
    date_hierarchy = 'start_time'
    readonly_fields = ['created_at', 'updated_at']


@admin.register(BodyMeasurement)
class BodyMeasurementAdmin(admin.ModelAdmin):
    list_display = ['measurement_id', 'whoop_user', 'weight_kg', 'height_meters', 'measured_at']
    list_filter = ['measured_at', 'whoop_user']
    search_fields = ['measurement_id', 'whoop_user__user__username']
    date_hierarchy = 'measured_at'
    readonly_fields = ['created_at', 'updated_at']