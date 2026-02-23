# 🌍 TravelMate - Travel Partner Matching Platform

> **A matrimony-inspired travel companion matching platform**
> Find your perfect travel companion based on shared destinations, travel style, and budget.

---

## 🎯 Product Vision

TravelMate solves the problem of solo travelers feeling anxious about traveling alone and wanting to find compatible companions. Instead of joining random travel groups, users get **personalized matching** based on their travel preferences, similar to matrimony apps but for travel companionship.

### What Makes This Unique
- **Personalized Matching**: Multi-factor compatibility algorithm (not just group joining)
- **Privacy-First Design**: Contact/chat only after mutual acceptance
- **Trust System**: Ratings and reviews from actual trip companions
- **Real Market Value**: Solves a genuine travel industry problem

---

## 🏗️ Architecture Overview

### Database Models

```
User (Django Default)
  ├─ TravelProfile (1-to-1)
  ├─ TravelRequest (sent/received - 1-to-many)
  ├─ TravelReview (given/received - 1-to-many)
  └─ TravelGroup (legacy - kept for compatibility)

TravelProfile
  ├─ Travel preferences (style, budget, duration)
  ├─ Primary destination
  ├─ Bio and profile picture
  ├─ Demographics (age, gender, languages)
  └─ Rating (from reviews)

TravelRequest
  ├─ Sender & Receiver (Users)
  ├─ Status: pending/accepted/rejected/cancelled
  ├─ Trip details (destination, dates)
  └─ Message

TravelReview
  ├─ From & To (Users)
  ├─ Rating (1-5 stars)
  ├─ Comment
  └─ Reference to TravelRequest

TravelDestination (Reference Data)
  ├─ Name
  ├─ Region
  ├─ Description
  └─ Best season
```

### Matching Algorithm

The system uses a **multi-factor scoring algorithm**:

```
COMPATIBILITY SCORE (0-100):
- Destination Match (30 pts)        → Same destination = perfect match
- Travel Style Match (25 pts)       → Adventure/Luxury/etc compatibility
- Budget Alignment (25 pts)         → Avoiding Budget + Luxury clash
- Duration Match (15 pts)           → 1-3 days vs 1+ months
- Partner Preference Bonus (5 pts)  → Open-minded travelers
```

**Example**: Two users both going to Bali, both Adventure travelers, both have Medium budgets = **85-90% match** ✓

---

## 🚀 Features

### Phase 1: Core Matching (✅ IMPLEMENTED)

#### 1. **Travel Profile Setup**
- Path: `/setup-profile/`
- Users create detailed travel preferences
- Profile completeness tracking
- Picture upload support

#### 2. **Discover Page**
- Path: `/discover/`
- Shows suggested partners with match scores
- Filter by destination, style, budget
- Card-based UI with match reasons explained

#### 3. **Partner Profile Viewing**
- Path: `/partner/<user_id>/`
- Full profile with travel preferences
- Rating and reviews from past partners
- "Send Travel Request" button

#### 4. **Travel Request Flow**
- **Send**: User initiates request with optional message
- **Receive**: Other user sees notification
- **Respond**: Accept or reject with optional reason
- **Status**: Pending → Accepted/Rejected

#### 5. **Accepted Partners Management**
- Path: `/accepted-partners/`
- View all travel companions
- Leave reviews after trip
- Rating system (1-5 stars with comments)

#### 6. **Unified Dashboard**
- Quick stats (pending requests, accepted partners)
- Recent activity snapshot
- Profile completeness indicator
- Quick action buttons

---

## 📁 Project Structure

```
travel_together/
├── manage.py
├── db.sqlite3
│
├── travel_together/              # Project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── user/                         # Main app
│   ├── models.py                 # All database models
│   ├── views.py                  # All view logic
│   ├── urls.py                   # URL routing
│   ├── admin.py                  # Admin interface
│   ├── matching.py               # Matching algorithm ⭐
│   │
│   ├── management/
│   │   └── commands/
│   │       └── populate_destinations.py
│   │
│   ├── migrations/
│   │   └── 0004_traveldestination_travelprofile...
│   │
│   └── templates/user/
│       ├── setup_profile.html           # Profile creation
│       ├── discover.html                # Browse partners
│       ├── partner_profile.html         # Partner detail view
│       ├── view_requests.html           # Request management
│       ├── accepted_partners.html       # Travel partners
│       ├── leave_review.html            # Review/rating
│       └── dashboard.html               # Main hub
│
└── templates/
    └── base.html                 # Base layout & styling
```

---

## 🔄 User Journey

### New User Flow

```
1. REGISTER / LOGIN
   ↓
2. SETUP PROFILE
   - Choose destination
   - Select travel style/budget
   - Add bio and photo
   ↓
3. DISCOVER PAGE
   - See suggested partners (sorted by compatibility)
   - Understand match reasons
   ↓
4. SEND REQUEST
   - View partner profile
   - Send travel request with optional message
   ↓
5. RECEIVE REQUEST (from others)
   - Review sender's profile
   - Accept or reject
   ↓
6. AFTER ACCEPTANCE
   - Partner appears in "Travel Partners"
   - Leave rating & review
   - Build traveler reputation
```

---

## 🛠️ Technical Stack

- **Backend**: Django 6.0+
- **Database**: SQLite (development) / PostgreSQL (production)
- **Frontend**: Bootstrap 5 + HTML/CSS
- **Image Handling**: Pillow
- **No external AI/ML**: Uses simple logical matching

---

## 🚀 Getting Started

### 1. Installation

```bash
# Navigate to project
cd travel_together

# Activate virtual environment
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate     # macOS/Linux

# Install dependencies (if needed)
pip install django pillow

# Run migrations
python manage.py migrate

# Populate destinations
python manage.py populate_destinations

# Create superuser (admin)
python manage.py createsuperuser
```

### 2. Start Development Server

```bash
cd travel_together
python manage.py runserver
```

Visit: `http://localhost:8000/`

### 3. Admin Panel

Access at: `http://localhost:8000/admin/`

Features:
- Create/manage TravelDestinations
- View user profiles and completion status
- Monitor travel requests
- See user ratings and reviews

---

## 📊 Key Matching Logic

### File: `user/matching.py`

```python
def calculate_compatibility(user1_profile, user2_profile):
    """
    Returns (score: 0-100, reasons: list)
    
    Scoring breakdown:
    - Same destination: +30 pts
    - Same travel style: +25 pts (or +15 if complementary)
    - Compatible budgets: +25 pts
    - Same duration: +15 pts
    - Open to partners: +5 pts
    """
```

### Example Matches

| User A | User B | Destination | Style | Budget | Score | Match? |
|--------|--------|-------------|-------|--------|-------|--------|
| Bali, Adventure, Budget | Bali, Adventure, Budget | ✓ | ✓ | ✓ | 100% | ✅ |
| Bali, Adventure, Budget | Bali, Leisure, Mid-range | ✓ | ✗ | ✗ | 45% | ❌ |
| Tokyo, Leisure, Luxury | Tokyo, Leisure, Premium | ✓ | ✓ | ✓ | 100% | ✅ |

---

## 🎨 UI/UX Highlights

### Color Scheme
- **Primary**: Blues (#667eea, #007bff)
- **Success**: Green (#28a745) - For accepted partners
- **Warning**: Yellow (#ffc107) - For pending requests
- **Danger**: Red (#dc3545) - For rejections

### Key Pages

#### Discover Page
- Grid layout of partner cards
- Match score badges
- Quick match reasons
- "View Profile" and "Send Request" buttons

#### Partner Profile Page
- Large profile picture
- Travel preferences in detail
- 5-star rating display
- Reviews from previous partners
- Send request modal with trip details

#### Dashboard
- Quick stats overview
- Recent received requests (quick accept/reject)
- Active travel partners
- Profile completion progress bar

---

## 🔐 Privacy & Security

### Request-based Privacy
- **Before acceptance**: Limited profile visibility
- **After acceptance**: Full profile + can communicate
- **Contact info**: Only shared after mutual acceptance

### Safety Features
- Review system builds trust
- Report/block functionality (Phase 2)
- User ratings visible on profiles
- Admin moderation tools

---

## 🚀 Deployment Ready

### Files for Production

1. **settings.py** adjustments needed:
```python
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com']
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'travelmate_db',
        ...
    }
}
```

2. **Static files collection**:
```bash
python manage.py collectstatic
```

3. **Recommended hosting**: Heroku, Railway, PythonAnywhere

---

## 📈 Future Roadmap

### Phase 2: Social Features
- [ ] Real-time messaging between matched partners
- [ ] Itinerary sharing
- [ ] Group chat for planned trips
- [ ] User blocking and reporting

### Phase 3: Trust & Safety
- [ ] Email verification
- [ ] Phone verification option
- [ ] Background checks (optional)
- [ ] Advanced moderation dashboard

### Phase 4: Monetization
- [ ] Premium profiles (verified travelers)
- [ ] Advanced filtering
- [ ] Sponsored partner suggestions
- [ ] Travel insurance partnerships

### Phase 5: Mobile App
- [ ] Native iOS/Android app
- [ ] Push notifications
- [ ] Location-based matching
- [ ] Video call integration

---

## 🧪 Testing

### Sample Data for Testing

Admin panel: `http://localhost:8000/admin/`

1. Create 2-3 test users with profiles
2. All going to same destination (e.g., Bali)
3. Similar travel styles
4. Test send/accept/review flow

---

## 📚 Code Examples

### Get Suggested Partners
```python
from user.matching import get_suggested_partners

partners = get_suggested_partners(request.user, limit=10)
# Returns: [{profile, user, score, reasons}, ...]
```

### Calculate Compatibility
```python
from user.matching import calculate_compatibility

score, reasons = calculate_compatibility(profile1, profile2)
print(f"Match: {score}%")
print(f"Reasons: {reasons}")
```

---

## 🤝 Contributing

This is a portfolio project. To extend:

1. Fork/clone the repo
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Make changes respecting the existing architecture
4. Test thoroughly
5. Commit and push
6. Open pull request

---

## 📖 Documentation

### Key Files to Read

1. **Models**: `user/models.py` - All database structures
2. **Algorithm**: `user/matching.py` - Matching logic
3. **Views**: `user/views.py` - All route handlers
4. **URLs**: `user/urls.py` - URL mapping

### Understanding the Matching

The matching algorithm prioritizes:
1. **Destination** (most important - 30%)
2. **Travel Style** (25%)
3. **Budget** (25%)
4. **Trip Duration** (15%)
5. **Openness** (5%)

Users with score >= 50 are shown as suggestions.

---

## 🐛 Common Issues

### Profile Not Showing in Discover
- Ensure profile is marked as `is_visible = True`
- Profile must have `primary_destination` set
- Must have profile_complete or 60%+ completion

### No Matches Found
- Check if other users have same destination
- Ensure both have visible profiles
- Check matching algorithm in `user/matching.py`

### Registration Issues
- Check admin panel to see if user created
- Verify email format
- Check database logs: `python manage.py dbshell`

---

## 📞 Support

For issues or questions:
1. Check Django error messages (browser console)
2. Review `user/admin.py` to inspect data
3. Check `user/matching.py` for algorithm issues
4. Review tests in console: `python manage.py test`

---

## 📄 License

This project is for educational and portfolio purposes. Feel free to use as reference or template.

---

## ✨ Key Achievements

✅ **Unique Product Vision**: Matrimony-inspired travel matching
✅ **Real Database Design**: Normalized, scalable schema
✅ **Smart Algorithm**: Multi-factor compatibility scoring
✅ **Privacy-Focused**: Request-based interaction model
✅ **Trust System**: Reviews and ratings
✅ **Production-Ready**: Deployable architecture
✅ **User-Centric Design**: Beautiful, intuitive UI
✅ **Beginner-Friendly Code**: Clean, well-documented

---

## 🎓 Learning Resources

This project demonstrates:
- Django models and migrations
- ORM queries and relationships
- Views and URL routing
- Template inheritance and rendering
- Form handling and validation
- Authentication and authorization
- Business logic (matching algorithm)
- Database design principles
- Admin interface customization
- Bootstrap UI framework

---

**Created**: January 2026
**Status**: ✅ Phase 1 Complete & Deployed
**Current Version**: 1.0.0
