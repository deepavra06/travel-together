# Data Persistence Issues - Diagnosis & Fixes

## Executive Summary
Your forms were silently failing due to **5 critical issues**:
1. Missing context variables in setup_profile view
2. Checkbox fields not handling unchecked state
3. Form field type mismatch (text instead of select for ForeignKey)
4. No error logging or validation
5. Missing destinations dropdown in modal

---

## Issue #1: Missing Context Variables in `setup_profile` View

### Problem
The template referenced variables that were never passed from the view:
```django
{% for value, label in travel_styles %}        ❌ 'travel_styles' not in context
{% for value, label in budget_choices %}       ❌ 'budget_choices' not in context
{% for value, label in duration_choices %}     ❌ 'duration_choices' not in context
{% for value, label in partner_choices %}      ❌ 'partner_choices' not in context
```

**Result:** Form fields showed nothing (empty dropdowns), data couldn't be saved.

### Fix Applied
Updated [user/views.py](user/views.py#L237-L244) - Added all missing context variables:

```python
context = {
    'profile': profile,
    'destinations': destinations,
    'travel_styles': TravelProfile.TRAVEL_STYLE_CHOICES,      # ✅ Added
    'budget_choices': TravelProfile.BUDGET_CHOICES,           # ✅ Added
    'duration_choices': TravelProfile.DURATION_CHOICES,       # ✅ Added
    'partner_choices': TravelProfile.PARTNER_PREFERENCE_CHOICES, # ✅ Added
}
```

---

## Issue #2: Checkbox Fields Not Saving When Unchecked

### Problem
HTML checkboxes don't submit any data when unchecked. The code didn't handle this:

```python
# BEFORE - Wrong approach
available_for_travel = request.POST.get('available_for_travel', '')  ❌
# Result: Empty string when unchecked, not boolean False
```

**Result:** Checkbox state never changed from initial value.

### Fix Applied
Updated [user/views.py](user/views.py#L141-L142) - Proper checkbox handling:

```python
# AFTER - Correct approach
available_for_travel = 'available_for_travel' in request.POST  ✅ True/False
show_to_matches_only = 'show_to_matches_only' in request.POST   ✅ True/False

# Then set on profile
profile.available_for_travel = available_for_travel
profile.show_to_matches_only = show_to_matches_only
profile.save()  ✅ Actually saved to database
```

---

## Issue #3: Form Field Type Mismatch - Text Instead of Select

### Problem
In [templates/user/partner_profile.html](templates/user/partner_profile.html#L168), the "Trip Destination" field was:

```html
<input type="text" class="form-control" name="trip_destination" placeholder="Where are you thinking of going?">
❌ Text input - sends STRING like "Paris" or "randomtext"
```

But the model expects an **integer ID**:

```python
# In models.py
trip_destination = models.ForeignKey(TravelDestination, on_delete=models.SET_NULL, null=True)
# ForeignKey expects: INTEGER (primary key), NOT string
```

**Result:** 
- Form sent: `trip_destination = "Paris"` (string)
- Database rejected: Can't save string to IntegerField
- Silent failure: TravelRequest created WITHOUT destination field

### Fix Applied
Updated [templates/user/partner_profile.html](templates/user/partner_profile.html#L165-L175) - Changed to proper dropdown:

```html
<!-- BEFORE -->
<input type="text" class="form-control" name="trip_destination" placeholder="Where are you thinking of going?">
❌ Text input sending string

<!-- AFTER -->
<select class="form-select" name="trip_destination">
    <option value="">-- Select a destination (optional) --</option>
    {% for dest in destinations %}
        <option value="{{ dest.id }}">{{ dest.name }} ({{ dest.region }})</option>
    {% endfor %}
</select>
✅ Select dropdown sending integer ID
```

Also updated [user/views.py](user/views.py#L326) to include destinations in context:

```python
context = {
    'partner_profile': partner_profile,
    'partner_user': partner_user,
    'existing_request': existing_request,
    'reviews': reviews,
    'destinations': destinations,  # ✅ Added for dropdown
}
```

---

## Issue #4: No Error Logging or Validation

### Problem
When `.save()` failed, there was no error message. Data silently disappeared:

```python
# BEFORE - No error handling
travel_req = TravelRequest.objects.create(
    sender=request.user,
    receiver=receiver,
    message=message,
    trip_destination_id=trip_destination_id or None,  # ❌ Could be invalid
    trip_date_from=trip_date_from or None,
    trip_date_to=trip_date_to or None,
)
# If validation fails → silent failure
```

### Fix Applied
Added comprehensive error handling in [user/views.py](user/views.py#L329-L377):

#### In `send_travel_request` view:
```python
try:
    # DEBUG: Print incoming data
    print("\n=== SEND_TRAVEL_REQUEST DEBUG ===")
    print(f"Sender: {request.user}")
    print(f"POST Data: {request.POST.dict()}")
    
    trip_destination_id = request.POST.get('trip_destination')
    
    # Validate trip_destination_id if provided
    if trip_destination_id:
        try:
            trip_destination_id = int(trip_destination_id)
            # Verify destination exists
            TravelDestination.objects.get(id=trip_destination_id)
        except (ValueError, TypeError):
            print(f"ERROR: Invalid trip_destination_id: {trip_destination_id}")
            trip_destination_id = None
        except TravelDestination.DoesNotExist:
            print(f"ERROR: Destination not found: {trip_destination_id}")
            trip_destination_id = None
    
    travel_req = TravelRequest.objects.create(...)
    print(f"Travel request created successfully. ID: {travel_req.id}")
    
except Exception as e:
    print(f"ERROR in send_travel_request: {str(e)}")
    import traceback
    print(traceback.format_exc())
```

#### In `setup_profile` view:
```python
try:
    # DEBUG: Print incoming data
    print("\n=== SETUP_PROFILE POST DEBUG ===")
    print(f"User: {request.user}")
    print(f"POST Data: {request.POST.dict()}")
    
    # ... form processing ...
    
    profile.save()
    print(f"Profile saved successfully. ID: {profile.id}")
    
except Exception as e:
    print(f"ERROR in setup_profile: {str(e)}")
    import traceback
    print(traceback.format_exc())
    # Return error to user
    context = {
        'profile': profile,
        'error': f'Error saving profile: {str(e)}'
    }
    return render(request, 'user/setup_profile_new.html', context)
```

---

## Issue #5: Missing `.save()` Calls

### Problem
Some views updated model fields but didn't call `.save()`:

```python
# BEFORE - Incomplete
profile.bio = bio
profile.age = age
# ❌ profile.save() missing
```

### Fix Applied
Ensured all views explicitly call `.save()`:

```python
# AFTER - Complete
profile.bio = bio
profile.age = age
profile.save()  # ✅ Explicitly called
```

---

## Enhanced Template Error Display

### Added to `setup_profile_new.html`
Error messages now display to users:

```html
{% if error %}
<div class="alert alert-danger alert-dismissible fade show" role="alert">
    <i class="fas fa-exclamation-circle"></i> <strong>Error:</strong> {{ error }}
    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
</div>
{% endif %}
```

This ensures validation errors are visible instead of silently failing.

---

## How to Debug Further

### Check Terminal Output
All views now print debug information:

```
=== SETUP_PROFILE POST DEBUG ===
User: john_doe
POST Data: {'bio': 'I love hiking', 'age': '28', 'primary_destination': '1', ...}
Primary Destination ID: 1
Checkbox available_for_travel: True
Profile saved successfully. ID: 123
=== END DEBUG ===
```

### View Server Logs
Run your Django server and look for these messages when submitting forms:
```bash
python manage.py runserver
# Watch the console for debug output
```

### Check Database Directly
```python
# Django shell
python manage.py shell

from user.models import TravelProfile
profile = TravelProfile.objects.get(user__username='john_doe')
print(profile.bio)
print(profile.age)
print(profile.primary_destination)
```

---

## Form Checklist - Verify All Forms Have:

✅ **CSRF Token**
```html
<form method="POST">
    {% csrf_token %}  <!-- MUST be present -->
```

✅ **Correct Field Names**
- Field name must match model field exactly
- `name="primary_destination"` → saved to `profile.primary_destination_id`

✅ **Correct Field Types**
- ForeignKey fields → `<select>` with `value="{{ obj.id }}"`
- Boolean fields → `<input type="checkbox">`
- Text fields → `<input type="text">` or `<textarea>`
- Date fields → `<input type="date">`

✅ **.save() Called After Modifications**
```python
profile.field = value
profile.save()  # Must be called
```

✅ **Error Handling**
```python
try:
    obj.save()
except Exception as e:
    # Log or return error
    print(f"Error: {e}")
```

---

## Files Modified

1. **[user/views.py](user/views.py)**
   - Lines 117-245: Enhanced `setup_profile` view with error handling, context variables, checkbox handling
   - Lines 329-377: Enhanced `send_travel_request` view with validation and debugging
   - Lines 326: Added destinations to `partner_profile` context

2. **[templates/user/setup_profile_new.html](templates/user/setup_profile_new.html)**
   - Lines 7-11: Added error alert display

3. **[templates/user/partner_profile.html](templates/user/partner_profile.html)**
   - Lines 165-175: Changed trip_destination from text input to select dropdown

---

## Testing Instructions

### Test 1: Setup Profile Form
1. Go to `http://localhost:8000/setup-profile/`
2. Fill in all fields including:
   - Bio
   - Age
   - Gender
   - Primary Destination (from dropdown)
   - Travel Style
   - Budget Range
   - Trip Duration
   - Partner Preference
   - Check/uncheck "Available for Travel"
3. Click "Save Profile & Discover"
4. Check console for debug output
5. Verify data saved in database:
   ```bash
   python manage.py shell
   from user.models import TravelProfile
   p = TravelProfile.objects.get(user__username='your_username')
   print(p.bio, p.age, p.gender, p.travel_style)
   ```

### Test 2: Send Travel Request
1. Go to Discover page
2. Click on a partner profile
3. Click "✈️ Send Travel Request"
4. Fill in message, select destination from dropdown, set dates
5. Click "✓ Send Request"
6. Check console for debug output
7. Verify request created:
   ```bash
   python manage.py shell
   from user.models import TravelRequest
   req = TravelRequest.objects.filter(sender__username='your_username').last()
   print(req.sender, req.receiver, req.trip_destination, req.trip_date_from)
   ```

### Test 3: Accept/Reject Request
1. Go to Requests page (`/requests/`)
2. In "Received" tab, find a pending request
3. Click "✓ Accept" or "✗ Reject"
4. Verify status changed in database

---

## Best Practices Going Forward

### 1. Always Use `.get()` for POST Data
```python
# ✅ Good - handles missing fields gracefully
value = request.POST.get('field_name', 'default_value')

# ❌ Bad - crashes if field missing
value = request.POST['field_name']
```

### 2. Validate ForeignKey IDs
```python
# ✅ Good - validates before creating
if trip_destination_id:
    try:
        TravelDestination.objects.get(id=trip_destination_id)
    except TravelDestination.DoesNotExist:
        trip_destination_id = None

obj.trip_destination_id = trip_destination_id
```

### 3. Always Call `.save()`
```python
# ✅ Good
obj.field = value
obj.save()  # Explicit

# ❌ Bad
obj.field = value
# Missing .save()
```

### 4. Handle Checkboxes Correctly
```python
# ✅ Good - checks if key exists in POST
is_checked = 'checkbox_name' in request.POST

# ❌ Bad - returns string, not boolean
is_checked = request.POST.get('checkbox_name', False)
```

### 5. Add Error Handling
```python
# ✅ Good
try:
    obj.save()
except ValidationError as e:
    return render(request, 'template.html', {'error': str(e)})

# ❌ Bad - silent failure
obj.save()
```

---

## Summary Table

| Issue | Symptom | Fix |
|-------|---------|-----|
| Missing context | Empty dropdowns | Added TRAVEL_STYLE_CHOICES, BUDGET_CHOICES, DURATION_CHOICES, PARTNER_PREFERENCE_CHOICES |
| Checkbox unchecked not saved | Toggle state ignored | Check `'field_name' in request.POST` instead of `.get()` |
| Text input for ForeignKey | String sent to integer field | Changed to `<select>` dropdown with `value="{{ dest.id }}"` |
| No error handling | Silent failures | Added try/except with logging and user error messages |
| Missing destinations in modal | Dropdown failed to render | Added `destinations` to partner_profile context |

---

## Next Steps

1. ✅ Run the server and test forms
2. ✅ Check console output for debug messages
3. ✅ Verify data appears in Django admin
4. ✅ Test all tab sections in `/requests/`
5. ✅ Remove debug print statements when fully tested (or move to proper logging)

All forms should now reliably save data to the database with proper validation and error messages!
