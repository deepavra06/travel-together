# 🚀 TravelMate Quick Start Guide

## First Time Setup (5 mins)

### Step 1: Start the Server
```bash
cd c:\Users\AVRADEEP\OneDrive\Desktop\TravelTogether\travel_together
python manage.py runserver
```

Visit: **http://localhost:8000/**

### Step 2: Create Your First Test User
1. Go to: **http://localhost:8000/register/**
2. Fill in:
   - Username: `testuser1`
   - Email: `test1@example.com`
   - Password: `test123456`
3. Click Register

### Step 3: Setup Travel Profile
1. After registration, go to: **http://localhost:8000/setup-profile/**
2. Fill in:
   - **Travel Bio**: "Love hiking and exploring new cultures"
   - **Age**: 28
   - **Gender**: Select your choice
   - **Primary Destination**: "Bali" (or any destination)
   - **Travel Style**: "Adventure"
   - **Budget**: "Budget"
   - **Duration**: "1-4 weeks"
   - **Partner Preference**: "Mixed"
3. Click "Save Profile & Find Partners"

### Step 4: Create Second Test User
Repeat Steps 2-3 with:
- Username: `testuser2`
- Same destination (Bali)
- Similar travel style (Adventure or Leisure)
- Similar budget (Budget or Mid-range)

### Step 5: Test Matching
1. Login as `testuser1`
2. Go to: **http://localhost:8000/discover/**
3. You should see `testuser2` as a suggested partner!
4. Click "Send Travel Request"
5. Add optional message and submit

### Step 6: Accept Request
1. Login as `testuser2`
2. Go to: **http://localhost:8000/dashboard/**
3. See the request from `testuser1` in "Travel Requests Received"
4. Click "Accept"
5. Go to "Accepted Partners" to see your travel match!

### Step 7: Leave Review
1. Click "Leave Review" on partner card
2. Select 5 stars ⭐
3. Add comment: "Great travel companion!"
4. Submit review

---

## 📊 Admin Panel

### Access Admin
Go to: **http://localhost:8000/admin/**

**Default login**: (if you created superuser)
```bash
python manage.py createsuperuser
```

### Admin Features

#### 1. **TravelDestinations**
- View all 29 pre-loaded destinations
- Add new destinations
- Edit region, season, description

#### 2. **Travel Profiles**
- See user profile completion %
- Check travel preferences
- View ratings and review counts
- Enable/disable visibility

#### 3. **Travel Requests**
- Monitor all requests (pending/accepted/rejected)
- See request messages
- Admin can manually update status

#### 4. **Travel Reviews**
- View all reviews and ratings
- Check rating distribution
- See review comments

---

## 🧪 Testing Checklist

### Basic Flow
- [ ] Register new user
- [ ] Setup travel profile
- [ ] Browse discover page
- [ ] View partner profile
- [ ] Send travel request
- [ ] Receive and accept request
- [ ] Leave review

### Edge Cases
- [ ] User with incomplete profile can't see matches
- [ ] Can't send request to same user
- [ ] Can't send duplicate requests
- [ ] Rejected request prevents re-requesting

### Matching Logic
- [ ] Same destination shows high match score
- [ ] Different budgets (Budget + Luxury) = low match
- [ ] Mixed travel styles show complementary reasoning

---

## 🎮 Sample Scenarios

### Scenario 1: Perfect Match
```
User A: Bali + Adventure + Budget + 1-4 weeks
User B: Bali + Adventure + Budget + 1-4 weeks
Expected: 100% match ✅
```

### Scenario 2: Compatible Mix
```
User A: Bali + Adventure + Budget + 1-4 weeks
User B: Bali + Leisure + Mid-range + 1-4 weeks
Expected: 60-70% match
```

### Scenario 3: Poor Match
```
User A: Bali + Budget + 1-3 days
User B: Tokyo + Luxury + 1+ months
Expected: <30% (different destination - no show)
```

---

## 📱 URL Reference

| Page | URL | Purpose |
|------|-----|---------|
| Home | `/` | Home page |
| Register | `/register/` | Create account |
| Login | `/login/` | Login to account |
| Dashboard | `/dashboard/` | Main hub |
| Setup Profile | `/setup-profile/` | Create travel preferences |
| Discover | `/discover/` | Browse suggested partners |
| Partner Profile | `/partner/<id>/` | View partner details |
| Send Request | `/send-request/<id>/` | Send travel request (POST) |
| View Requests | `/requests/` | Manage all requests |
| Respond Request | `/respond-request/<id>/` | Accept/reject (POST) |
| Accepted Partners | `/accepted-partners/` | View travel companions |
| Leave Review | `/leave-review/<id>/` | Rate a partner |
| Admin | `/admin/` | Django admin panel |

---

## 🔍 Key Metrics to Track

After setup, check:

1. **Users Created**: Admin panel > Users
2. **Profiles Completed**: Admin panel > Travel Profiles (filter by profile_complete)
3. **Requests Sent**: Admin panel > Travel Requests (count pending)
4. **Matches Made**: Admin panel > Travel Requests (count accepted)
5. **Reviews Left**: Admin panel > Travel Reviews (count)

---

## 💾 Database Commands

### Backup Database
```bash
cp db.sqlite3 db.sqlite3.backup
```

### Reset Database (WARNING: DELETES ALL DATA)
```bash
rm db.sqlite3
python manage.py migrate
python manage.py populate_destinations
python manage.py createsuperuser
```

### View Database Contents (via Django shell)
```bash
python manage.py shell
```

Then in shell:
```python
from user.models import TravelProfile, TravelRequest
TravelProfile.objects.all().count()  # See profile count
TravelRequest.objects.all()          # See all requests
```

---

## 🎓 Key Code Locations

### Understanding the Matching Algorithm
📍 **File**: `user/matching.py`
- `calculate_compatibility()` - Main scoring function
- `get_suggested_partners()` - Returns top N partners
- `compatible_travel_styles()` - Style compatibility logic
- `compatible_budgets()` - Budget conflict detection

### Understanding the Views
📍 **File**: `user/views.py`
- `discover()` - Browse partners
- `send_travel_request()` - Send request
- `respond_request()` - Accept/reject
- `leave_review()` - Post trip review

### Understanding the Models
📍 **File**: `user/models.py`
- `TravelProfile` - User travel preferences
- `TravelRequest` - Matching requests
- `TravelReview` - Post-trip reviews
- `TravelDestination` - Destination reference data

---

## ⚠️ Common Errors & Fixes

### "Profile not visible in discover"
**Problem**: User exists but not shown in suggestions
**Solution**:
1. Check admin: Is `is_visible = True`?
2. Check admin: Is `primary_destination` set?
3. Check: Is profile_complete >= 60%?

### "No matching partners found"
**Problem**: Two users exist but show no match
**Solution**:
1. Verify both have SAME destination
2. Check match score: should be >= 50
3. Review matching.py logic

### "Can't login after registering"
**Problem**: User created but can't login
**Solution**:
1. Check admin panel > Users (user created?)
2. Verify password (case-sensitive)
3. Check email/username typo

---

## 📞 Debugging Tips

### View Active Users
```bash
python manage.py shell
>>> from django.contrib.auth.models import User
>>> User.objects.all().values('username', 'email')
```

### Check a User's Profile
```bash
>>> from user.models import TravelProfile
>>> p = TravelProfile.objects.get(user__username='testuser1')
>>> p.primary_destination
>>> p.travel_style
>>> p.is_visible
```

### See All Requests for User
```bash
>>> from user.models import TravelRequest
>>> TravelRequest.objects.filter(sender__username='testuser1')
```

### Get Match Score Manually
```bash
>>> from user.matching import calculate_compatibility
>>> p1 = TravelProfile.objects.get(user__username='testuser1')
>>> p2 = TravelProfile.objects.get(user__username='testuser2')
>>> score, reasons = calculate_compatibility(p1, p2)
>>> print(score, reasons)
```

---

## 🚢 Next Steps

### To Deploy to Production:

1. **Update settings.py**:
   - Set `DEBUG = False`
   - Add domain to `ALLOWED_HOSTS`
   - Set strong `SECRET_KEY`
   - Use PostgreSQL instead of SQLite

2. **Deploy Options**:
   - Heroku: `git push heroku main`
   - Railway: Connect GitHub repo
   - PythonAnywhere: Upload code

3. **Run on Server**:
   ```bash
   python manage.py collectstatic
   gunicorn travel_together.wsgi
   ```

---

## 📖 Resources

- Django Docs: https://docs.djangoproject.com/
- Bootstrap Docs: https://getbootstrap.com/docs/
- PostgreSQL: https://www.postgresql.org/

---

**🎉 You're all set! Start exploring TravelMate!**
