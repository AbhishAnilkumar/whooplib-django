from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta


class WhoopUser(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='whoop_user')
    whoop_user_id = models.CharField(max_length=100,unique=True,help_text="unique whoop user ID")
    access_token = models.TextField()
    refresh_token = models.TextField()
    token_expires_at = models.DateTimeField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'whooplib_whoop_user'
        verbose_name = 'Whoop User'
        verbose_name_plural = 'Whoop Users'
    
    def __str__(self):
        return f"WhoopUser for {self.user.username}"
    
    def is_token_expired(self):
        """Access token expiry check"""
        return timezone.now() >= self.token_expires_at
    
    @property
    def needs_refresh(self):
        buffer = timezone.timedelta(minutes=5)
        return timezone.now() >= (self.token_expires_at - buffer)


class Cycle(models.Model):
    """
    A cycle includes sleep, recovery, and strain data.
    """
    whoop_user = models.ForeignKey(WhoopUser, on_delete=models.CASCADE, related_name='cycles')
    cycle_id = models.CharField(max_length=100, unique=True, help_text="Whoop's unique cycle ID")
    
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)    
    recovery_score = models.FloatField(null=True, blank=True)
    sleep_performance_percentage = models.FloatField(null=True, blank=True)
    strain = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'whooplib_cycle'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['whoop_user', '-start_time']),
        ]
    
    def __str__(self):
        return f"Cycle {self.cycle_id} - {self.start_time.date()}"


class SleepRecord(models.Model):
    whoop_user = models.ForeignKey(WhoopUser,on_delete=models.CASCADE,related_name='sleep_records')
    sleep_id = models.CharField(max_length=100,unique=True,help_text="Whoop's unique sleep ID")
    cycle = models.ForeignKey(Cycle,on_delete=models.SET_NULL,null=True,blank=True,related_name='sleep_records')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    timezone_offset = models.CharField(max_length=10, default='+00:00')
    score = models.IntegerField(null=True, blank=True, help_text="Sleep score (0-100)")
    total_sleep_duration_ms = models.BigIntegerField(help_text="Total sleep in milliseconds")
    total_in_bed_duration_ms = models.BigIntegerField(help_text="Total time in bed in milliseconds")
    light_sleep_duration_ms = models.BigIntegerField(null=True, blank=True)
    deep_sleep_duration_ms = models.BigIntegerField(null=True, blank=True)
    rem_sleep_duration_ms = models.BigIntegerField(null=True, blank=True)
    awake_duration_ms = models.BigIntegerField(null=True, blank=True)
    sleep_efficiency_percentage = models.FloatField(null=True, blank=True)
    respiratory_rate = models.FloatField(null=True, blank=True, help_text="Breaths per minute")
    disturbances = models.IntegerField(null=True, blank=True)
    sleep_need_baseline_ms = models.BigIntegerField(null=True, blank=True)
    sleep_need_debt_ms = models.BigIntegerField(null=True, blank=True)
    sleep_need_strain_ms = models.BigIntegerField(null=True, blank=True)
    sleep_need_total_ms = models.BigIntegerField(null=True, blank=True)
    is_nap = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'whooplib_sleep'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['whoop_user', '-start_time']),
            models.Index(fields=['sleep_id']),
        ]
    
    def __str__(self):
        return f"Sleep {self.sleep_id} - {self.start_time.date()}"
    
    @property
    def total_sleep_hours(self):
        """in hours."""
        return self.total_sleep_duration_ms / (1000 * 60 * 60)
    
    @property
    def sleep_debt_hours(self):
        """in hours."""
        if self.sleep_need_debt_ms:
            return self.sleep_need_debt_ms / (1000 * 60 * 60)
        return 0


class Recovery(models.Model):

    whoop_user = models.ForeignKey(WhoopUser, on_delete=models.CASCADE, related_name='recoveries')
    recovery_id = models.CharField(max_length=100, unique=True, help_text="Whoop's unique recovery ID")
    cycle = models.OneToOneField(Cycle, on_delete=models.SET_NULL, null=True, blank=True, related_name='recovery')
    sleep_record = models.ForeignKey(SleepRecord, on_delete=models.SET_NULL, null=True, blank=True, related_name='recovery')
    
    created_at_whoop = models.DateTimeField(help_text="When recovery was calculated by Whoop")
    score = models.IntegerField(null=True, blank=True, help_text="Recovery score (0-100)")
    hrv_rmssd_ms = models.FloatField(null=True, blank=True, help_text="HRV in milliseconds")
    resting_heart_rate_bpm = models.IntegerField(null=True, blank=True)
    spo2_percentage = models.FloatField(null=True, blank=True)
    skin_temp_celsius = models.FloatField(null=True, blank=True)
    respiratory_rate_rpm = models.FloatField(null=True, blank=True, help_text="Breaths per minute")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'whooplib_recovery'
        ordering = ['-created_at_whoop']
        indexes = [
            models.Index(fields=['whoop_user', '-created_at_whoop']),
        ]
    
    def __str__(self):
        return f"Recovery {self.score}% - {self.created_at_whoop.date()}"


class Workout(models.Model):

    SPORT_CHOICES = [
        ('running', 'Running'),
        ('cycling', 'Cycling'),
        ('weightlifting', 'Weightlifting'),
        ('swimming', 'Swimming'),
        ('walking', 'Walking'),
        ('yoga', 'Yoga'),
        ('crossfit', 'CrossFit'),
        ('hiit', 'HIIT'),
        ('other', 'Other'),
    ]

    whoop_user = models.ForeignKey(WhoopUser, on_delete=models.CASCADE, related_name='workouts')
    workout_id = models.CharField(max_length=100, unique=True, help_text="Whoop's unique workout ID")
    cycle = models.ForeignKey(Cycle, on_delete=models.SET_NULL, null=True, blank=True, related_name='workouts')

    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    timezone_offset = models.CharField(max_length=10, default='+00:00')
    sport_name = models.CharField(max_length=100)
    sport_id = models.IntegerField(null=True, blank=True)
    strain = models.FloatField(null=True, blank=True)
    average_heart_rate_bpm = models.IntegerField(null=True, blank=True)
    max_heart_rate_bpm = models.IntegerField(null=True, blank=True)
    kilojoules = models.FloatField(null=True, blank=True)
    calories = models.FloatField(null=True, blank=True)
    distance_meters = models.FloatField(null=True, blank=True)
    altitude_gain_meters = models.FloatField(null=True, blank=True)
    altitude_change_meters = models.FloatField(null=True, blank=True)
    zone_zero_ms = models.BigIntegerField(null=True, blank=True)
    zone_one_ms = models.BigIntegerField(null=True, blank=True)
    zone_two_ms = models.BigIntegerField(null=True, blank=True)
    zone_three_ms = models.BigIntegerField(null=True, blank=True)
    zone_four_ms = models.BigIntegerField(null=True, blank=True)
    zone_five_ms = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'whooplib_workout'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['whoop_user', '-start_time']),
            models.Index(fields=['sport_name']),
        ]

    def __str__(self):
        return f"{self.sport_name} - {self.start_time.date()}"

    @property
    def duration_hours(self):
        duration = self.end_time - self.start_time
        return duration.total_seconds() / 3600

    @property
    def distance_km(self):
        if self.distance_meters:
            return self.distance_meters / 1000
        return None


class BodyMeasurement(models.Model):

    whoop_user = models.ForeignKey(WhoopUser, on_delete=models.CASCADE, related_name='body_measurements')
    measurement_id = models.CharField(max_length=100, unique=True, help_text="Whoop's unique measurement ID")

    measured_at = models.DateTimeField()
    height_meters = models.FloatField(null=True, blank=True)
    weight_kg = models.FloatField(null=True, blank=True)
    max_heart_rate_bpm = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'whooplib_body_measurement'
        ordering = ['-measured_at']
        indexes = [
            models.Index(fields=['whoop_user', '-measured_at']),
        ]

    def __str__(self):
        return f"Measurement - {self.measured_at.date()}"