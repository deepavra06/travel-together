# 🏗️ TravelMate System Architecture

## High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER BROWSER                             │
│                    (Bootstrap 5 Frontend)                         │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                    HTTP Requests
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DJANGO WEB SERVER                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  URL Router (urls.py)                                            │
│  ├─ /                ──► home()                                  │
│  ├─ /setup-profile/  ──► setup_profile()                        │
│  ├─ /discover/       ──► discover()                             │
│  ├─ /partner/<id>/   ──► partner_profile()                      │
│  ├─ /send-request/   ──► send_travel_request()                  │
│  ├─ /requests/       ──► view_requests()                        │
│  ├─ /respond-request/──► respond_request()                      │
│  ├─ /accepted-partners/── accepted_partners()                   │
│  └─ /leave-review/   ──► leave_review()                         │
│                                                                   │
└──────────────────┬──────────────────────────┬────────────────────┘
                   │                          │
          Business Logic                Template Rendering
                   │                          │
    ┌──────────────▼──────────────┐          ▼
    │  MATCHING ALGORITHM          │   Templates/
    │  (matching.py)               │   HTML Files
    │                              │
    │  • calculate_compatibility() │
    │  • get_suggested_partners()  │
    │  • compatible_styles()       │
    │  • compatible_budgets()      │
    │  • get_request_status_summary│
    └──────────────┬───────────────┘
                   │
        Data Access via ORM
                   │
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│              DJANGO ORM (Object-Relational Mapping)              │
├─────────────────────────────────────────────────────────────────┤
│  Models (models.py):                                             │
│  ├─ User (Django built-in)                                      │
│  ├─ TravelProfile         ───┐                                  │
│  ├─ TravelRequest         ───┼─► Relationships                  │
│  ├─ TravelReview          ───┤                                  │
│  └─ TravelDestination     ───┘                                  │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                   Database Queries
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                  SQLite DATABASE                                 │
│                  (db.sqlite3)                                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Tables:                                                         │
│  ├─ auth_user                                                    │
│  ├─ user_travelprofile                                          │
│  ├─ user_travelrequest                                          │
│  ├─ user_travelreview                                           │
│  ├─ user_traveldestination                                      │
│  └─ user_travlgroup (legacy)                                    │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Flow: User Discovery & Matching

```
USER A                          SYSTEM                          USER B
──────                          ──────                          ──────

1. Sets up profile
   └─► Chooses destination      
       (Bali)
       └─► Travel style (Adventure)
           └─► Budget (Budget)
               └─► Saves to TravelProfile

                              2. Admin populates
                                 29 destinations
                                 from populate_destinations.py
                                           │
                                           ▼
                                 TravelDestination table
                                      (29 records)

                                              User B also
                                              sets up profile
                                              (Same destination)
                                              ◄─────────┘

3. Clicks "Discover"
   │
   └─► discover() view called
       │
       └─► get_suggested_partners(user_a)
           │
           ├─► Query: TravelProfile.objects.filter(
           │         primary_destination=Bali,
           │         is_visible=True)
           │
           ├─► For each match:
           │   ├─ calculate_compatibility()
           │   │  ├─ Check destination ✓ (+30)
           │   │  ├─ Check style (+25)
           │   │  ├─ Check budget (+25)
           │   │  ├─ Check duration (+15)
           │   │  └─ Check preference (+5)
           │   │  = Total: 100% MATCH!
           │   │
           │   └─ Add to results
           │
           └─► Sort by score DESC
               └─► Return top 10

4. Sees "User B" card
   - Match score: 100%
   - Same destination ✓
   - Same style ✓
   
   └─► Clicks "Send Request"
       │
       └─► send_travel_request() view
           │
           └─► Creates TravelRequest
               ├─ sender = User A
               ├─ receiver = User B
               ├─ status = 'pending'
               └─ trip_destination = Bali

5. Views dashboard
   └─► Shows "1 request sent"        User B gets notification
                                      ──────────────────────
                                      Sees request in dashboard
                                      │
                                      └─► Clicks "View Requests"
                                          │
                                          └─► view_requests() view
                                              │
                                              └─► Shows received requests
                                                  ├─ From: User A
                                                  ├─ To: Bali
                                                  ├─ Status: ⏳ Pending
                                                  │
                                                  └─► Clicks "Accept"
                                                      │
                                                      └─► respond_request()
                                                          │
                                                          └─► TravelRequest
                                                              status = 'accepted'
                                                              responded_at = NOW

6. Refresh dashboard
   └─► "1 accepted partner"  │      7. Both see partner
                              │         in "Accepted Partners"
       └─► Goes to accepted_partners/
           │
           └─► Sees User B
               ├─ Profile picture
               ├─ Rating (4.8★)
               └─ [Leave Review] button

       └─► Clicks [Leave Review]
           │
           └─► leave_review() view
               │
               └─► Shows review form
                   │
                   └─► Submits:
                       ├─ Rating: 5★
                       └─ Comment: "Great traveler!"

8. TravelReview created
   ├─ from_user = User A
   ├─ to_user = User B
   ├─ rating = 5
   └─ comment = "Great traveler!"

   ├─► System updates User B's profile:
   │   └─ traveler_rating = avg(all_ratings)
   │   └─ review_count = count(all_reviews)
   │
   └─► Next time User B shows up in discover:
       └─ Will show rating ⭐ 5.0 (100 reviews)
```

---

## Database Schema (Visual)

```
╔═══════════════════════════════════════════════════════════════╗
║                    TRAVEL USERS                               ║
║ (Extended Django User Model)                                  ║
║─────────────────────────────────────────────────────────────  ║
║ id (PK)                          [1, 2, 3, ...]               ║
║ username                         [testuser1, testuser2, ...]  ║
║ email                            [test1@email.com, ...]       ║
║ password_hash                    [***encrypted***]            ║
║ is_authenticated                 [True]                       ║
╚═════════════════════════════════════════════════════════════════╝
         │           │              │          │
         │ 1:1       │ 1:1          │ 1:many   │ 1:many
         │           │              │          │
         ▼           ▼              ▼          ▼

╔════════════════════════╗  ╔═══════════════════════╗
║  TRAVEL PROFILES       ║  ║ AUTH_GROUP            ║
║────────────────────────║  ║───────────────────────║
║ id (PK)                ║  │ id, name              │
║ user_id (FK) ○─────────╫──┘                       ║
║ primary_destination_id ║─────┐                    ║
║ bio                    ║     │                    ║
║ travel_style           ║     │ 1:many             ║
║ budget_range           ║     │                    ║
║ travel_duration        ║     ▼                    ║
║ partner_preference     ║  ╔══════════════════════╗
║ age                    ║  ║ TRAVEL DESTINATIONS  ║
║ gender                 ║  ║──────────────────────║
║ languages              ║  ║ id (PK)              ║
║ traveler_rating        ║  ║ name                 ║
║ review_count           ║  ║ region               ║
║ profile_complete       ║  ║ description          ║
║ is_visible             ║  ║ best_season          ║
╚════════════════════════╝  ╚══════════════════════╝
         │
         │ 1:many (sender)
         │ 1:many (receiver)
         ▼
╔══════════════════════════════╗
║    TRAVEL REQUESTS           ║
║──────────────────────────────║
║ id (PK)                      ║
║ sender_id (FK) ─ User        ║
║ receiver_id (FK) ─ User      ║
║ trip_destination_id (FK)     ║
║ status (pending/accepted/...) ║
║ message                      ║
║ response_message             ║
║ sent_at                      ║
║ responded_at                 ║
╚══════════════════════════════╝
         │
         │ 1:many (reviews)
         ▼
╔══════════════════════════════╗
║    TRAVEL REVIEWS            ║
║──────────────────────────────║
║ id (PK)                      ║
║ from_user_id (FK) ─ User     ║
║ to_user_id (FK) ─ User       ║
║ trip_request_id (FK)         ║
║ rating (1-5)                 ║
║ comment                      ║
║ created_at                   ║
╚══════════════════════════════╝
```

---

## Request Processing Flow

```
HTTP REQUEST
    │
    ├─ GET /setup-profile/
    │  └─► setup_profile() view
    │      └─► Renders: setup_profile.html
    │          Form fields for profile
    │
    ├─ POST /setup-profile/
    │  └─► setup_profile() view
    │      ├─► Extract form data
    │      ├─► Validate inputs
    │      ├─► Save to TravelProfile
    │      ├─► Calculate profile_complete %
    │      └─► Redirect to /discover/
    │
    ├─ GET /discover/
    │  └─► discover() view
    │      ├─► Call get_suggested_partners()
    │      ├─► Render discover.html
    │      ├─► Pass: suggested_partners list
    │      ├─► Card loop: {profile, score, reasons}
    │      └─► Display match cards
    │
    ├─ GET /partner/123/
    │  └─► partner_profile(request, user_id=123) view
    │      ├─► Get user 123
    │      ├─► Get their TravelProfile
    │      ├─► Check for existing requests
    │      ├─► Fetch reviews
    │      ├─► Render partner_profile.html
    │      ├─► Modal for send request
    │      └─► Show all their travel info
    │
    ├─ POST /send-request/123/
    │  └─► send_travel_request(request, user_id=123) view
    │      ├─► Validate no existing request
    │      ├─► Create TravelRequest
    │      │   sender = request.user
    │      │   receiver = user 123
    │      │   status = 'pending'
    │      └─► Redirect back to partner profile
    │
    ├─ GET /requests/
    │  └─► view_requests() view
    │      ├─► Fetch received_pending requests
    │      ├─► Fetch sent requests
    │      ├─► Fetch accepted requests
    │      ├─► Render view_requests.html
    │      ├─► Tab 1: Received (pending)
    │      ├─► Tab 2: Sent (all statuses)
    │      └─► Tab 3: Accepted
    │
    ├─ POST /respond-request/456/
    │  └─► respond_request(request, request_id=456) view
    │      ├─► Get TravelRequest 456
    │      ├─► Check action (accept/reject)
    │      ├─► Update status
    │      ├─► Set responded_at timestamp
    │      ├─► Save optional response_message
    │      └─► Redirect to view_requests
    │
    ├─ GET /accepted-partners/
    │  └─► accepted_partners() view
    │      ├─► Get all accepted requests
    │      ├─► Get partner profiles
    │      ├─► Check if review already given
    │      ├─► Render accepted_partners.html
    │      └─► Show partner cards with review button
    │
    ├─ GET /leave-review/789/
    │  └─► leave_review(request, user_id=789) view
    │      ├─► Get partner user 789
    │      ├─► Check if they traveled together
    │      ├─► Get existing review (if any)
    │      ├─► Render leave_review.html
    │      ├─► Show 5-star rating selector
    │      └─► Show comment textarea
    │
    └─ POST /leave-review/789/
       └─► leave_review(request, user_id=789) view
           ├─► Create/update TravelReview
           ├─► Update Partner's profile:
           │   ├─ traveler_rating = avg
           │   └─ review_count = count
           └─► Redirect to accepted_partners
```

---

## Matching Algorithm Decision Tree

```
START: User A browsing discover page
│
├─► Get User A's TravelProfile
│
└─► CANDIDATE FILTERING
    │
    ├─► Query all TravelProfiles WHERE:
    │   ├─ is_visible = True
    │   ├─ NOT already sent/received request
    │   └─ primary_destination = User A's destination
    │
    └─► For each candidate (User B):
        │
        ├─ COMPATIBILITY SCORING
        │  │
        │  └─► calculate_compatibility(A, B)
        │      │
        │      ├─ Factor 1: DESTINATION
        │      │  if A.destination == B.destination:
        │      │    score += 30
        │      │  else:
        │      │    score += 0
        │      │
        │      ├─ Factor 2: TRAVEL STYLE
        │      │  if A.style == B.style:
        │      │    score += 25
        │      │  elif compatible_styles(A, B):
        │      │    score += 15
        │      │  else:
        │      │    score += 0
        │      │
        │      ├─ Factor 3: BUDGET
        │      │  if A.budget == B.budget:
        │      │    score += 25
        │      │  elif compatible_budgets(A, B):
        │      │    score += 25
        │      │  else:
        │      │    score += 0
        │      │
        │      ├─ Factor 4: DURATION
        │      │  if A.duration == B.duration:
        │      │    score += 15
        │      │  else:
        │      │    score += 0
        │      │
        │      └─ Factor 5: PREFERENCE
        │         if A.preference == "Mixed" OR B.preference == "Mixed":
        │           score += 5
        │         elif A.preference == B.preference:
        │           score += 5
        │         else:
        │           score += 0
        │      
        │      TOTAL SCORE: 0-100
        │
        ├─ THRESHOLD CHECK
        │  if score >= 50:
        │    ADD to suggestions ✓
        │  else:
        │    SKIP (too low match)
        │
        └─► Continue to next candidate

SORTING:
└─► Sort all matches by score DESC
    └─► Return top 10
```

---

## Admin Interface Flow

```
Admin User → /admin/
             │
             ├─► TravelDestination Management
             │   ├─ View all 29 destinations
             │   ├─ Add new destination
             │   │  └─ Name, Region, Description, Season
             │   ├─ Edit destination
             │   └─ Delete destination
             │
             ├─► TravelProfile Monitoring
             │   ├─ List all profiles
             │   ├─ Filter by:
             │   │  ├─ Travel style
             │   │  ├─ Budget range
             │   │  ├─ Visibility
             │   │  └─ Completion %
             │   ├─ View individual profile
             │   │  ├─ User details
             │   │  ├─ Travel preferences
             │   │  ├─ Rating
             │   │  └─ Review count
             │   └─ Edit/Delete profile
             │
             ├─► TravelRequest Management
             │   ├─ View all requests
             │   ├─ Filter by status
             │   │  ├─ Pending
             │   │  ├─ Accepted
             │   │  └─ Rejected
             │   ├─ See request details
             │   │  ├─ Sender
             │   │  ├─ Receiver
             │   │  ├─ Trip destination
             │   │  ├─ Message
             │   │  └─ Status history
             │   └─ Manually update status
             │
             └─► TravelReview Moderation
                 ├─ View all reviews
                 ├─ Filter by rating
                 ├─ Search by user
                 ├─ See review content
                 └─ Delete inappropriate reviews
```

---

## Session State Management

```
USER SESSION FLOW:

1. UNAUTHENTICATED
   ├─ Can view: home, register, login
   ├─ Can't view: protected pages (redirects to login)
   └─ Session ID: None

2. AUTHENTICATION
   └─ POST /login/ with username + password
      ├─ Django checks auth_user table
      ├─ Password hash verified
      ├─ Creates session
      ├─ Sets session cookie
      └─ Redirects to /dashboard/

3. AUTHENTICATED (Session Active)
   ├─ @login_required decorator checks:
   │  ├─ Is session valid?
   │  ├─ Does session user exist?
   │  └─ Is user active?
   │
   ├─ If yes: Allow access ✓
   ├─ If no: Redirect to /login/ ❌
   │
   └─ User can access:
      ├─ /setup-profile/
      ├─ /discover/
      ├─ /send-request/
      ├─ /requests/
      ├─ /leave-review/
      └─ /accepted-partners/

4. LOGOUT
   └─ POST /logout/
      ├─ Django deletes session
      ├─ Clears session cookie
      └─ Redirects to /login/
```

---

## Error Handling Flow

```
COMMON ERROR SCENARIOS:

1. Profile Not Visible
   ├─ User tries to discover
   ├─ discover() → get_suggested_partners()
   ├─ Filter: is_visible == False
   ├─ Returns: [] (empty list)
   └─ Display: "No partners found yet"

2. Can't Send Duplicate Request
   ├─ User tries to send request
   ├─ send_travel_request() checks:
   │  └─ existing = TravelRequest.objects.filter(
   │              Q(sender=user_a, receiver=user_b) |
   │              Q(sender=user_b, receiver=user_a)
   │           ).exclude(status='cancelled').exists()
   ├─ If exists == True:
   │  └─ Redirect back (silently fail or show message)
   └─ If exists == False:
      └─ Create new request ✓

3. Viewing Accepted Partner Profile
   ├─ User clicks accepted partner
   ├─ partner_profile() view loaded
   ├─ Check: Do they have active accepted request?
   ├─ If yes:
   │  └─ Show full profile ✓
   └─ If no:
      └─ Show limited profile

4. Review Already Left
   ├─ User tries to leave 2nd review
   ├─ leave_review() checks:
   │  └─ existing = TravelReview.objects.filter(
   │              from_user=user, to_user=partner)
   ├─ If existing:
   │  └─ UPDATE existing review ✓
   └─ If not:
      └─ CREATE new review ✓
```

---

**This architecture ensures:**
✅ Clean separation of concerns
✅ Efficient database queries
✅ Secure authentication
✅ Data integrity
✅ Scalable design
✅ Easy to extend
