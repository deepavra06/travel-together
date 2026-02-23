# Quick Reference: Django Form Best Practices

## The Golden Rules

### Rule 1: Always Use `.get()`
```python
# ✅ SAFE
name = request.POST.get('name', '')

# ❌ DANGEROUS
name = request.POST['name']  # KeyError if missing
```

### Rule 2: Checkboxes Need Special Handling
```python
# ✅ CORRECT - Check if key exists
is_active = 'is_active' in request.POST  # Returns True/False

# ❌ WRONG - Returns string or None
is_active = request.POST.get('is_active', False)  # Returns '' when unchecked
```

### Rule 3: ForeignKey = Integer ID, Not String
```python
# ✅ CORRECT - Select dropdown with ID values
<select name="category">
    <option value="{{ category.id }}">{{ category.name }}</option>
</select>

# ❌ WRONG - Text input
<input type="text" name="category" placeholder="Category name">
```

### Rule 4: Always Call `.save()`
```python
# ✅ CORRECT
obj.field = value
obj.save()  # Explicit save

# ❌ WRONG - Data never persists
obj.field = value
return redirect('home')
```

### Rule 5: Validate ForeignKey IDs
```python
# ✅ CORRECT
if fk_id:
    try:
        fk_id = int(fk_id)
        Model.objects.get(id=fk_id)
    except (ValueError, Model.DoesNotExist):
        fk_id = None
obj.fk_id = fk_id
obj.save()

# ❌ WRONG - Invalid ID silently fails
obj.fk_id = fk_id
obj.save()
```

---

## Form Template Checklist

Every form MUST have:

- [ ] `{% csrf_token %}` inside form tag
- [ ] `method="POST"` on form
- [ ] `name` attribute on EVERY input/select/textarea
- [ ] Correct input type:
  - Text: `<input type="text">`
  - Email: `<input type="email">`
  - Number: `<input type="number">`
  - Date: `<input type="date">`
  - Checkbox: `<input type="checkbox">`
  - Select: `<select>` with `<option value="...">`
  - TextArea: `<textarea name="..."></textarea>`
  - File: `<input type="file" name="...">`

### ✅ Perfect Form Template
```html
<form method="POST" action="{% url 'view_name' %}">
    {% csrf_token %}
    
    <!-- Text field -->
    <input type="text" name="title" class="form-control">
    
    <!-- Number field -->
    <input type="number" name="age" class="form-control" min="0" max="120">
    
    <!-- Select field (CharField with choices) -->
    <select name="status" class="form-select">
        <option value="pending">Pending</option>
        <option value="active">Active</option>
    </select>
    
    <!-- Select field (ForeignKey) -->
    <select name="category" class="form-select">
        {% for item in items %}
            <option value="{{ item.id }}">{{ item.name }}</option>
        {% endfor %}
    </select>
    
    <!-- Checkbox (Boolean) -->
    <input type="checkbox" name="is_featured" class="form-check-input">
    
    <!-- Textarea -->
    <textarea name="description" class="form-control" rows="3"></textarea>
    
    <!-- File upload -->
    <input type="file" name="image" class="form-control">
    
    <!-- Submit button -->
    <button type="submit" class="btn btn-primary">Save</button>
</form>

<!-- Error display -->
{% if error %}
    <div class="alert alert-danger">{{ error }}</div>
{% endif %}
```

---

## View Handler Checklist

Every POST handler MUST have:

- [ ] Extract all fields using `.get()`
- [ ] Validate required fields
- [ ] Convert types (string → int, date string → date object)
- [ ] Validate ForeignKey IDs
- [ ] Assign to model fields
- [ ] Call `.save()` explicitly
- [ ] Add try/except for errors
- [ ] Return with success/error handling
- [ ] Log debug information

### ✅ Perfect View Handler
```python
@login_required
@require_http_methods(["POST"])
def save_item(request):
    try:
        # DEBUG: Log incoming data
        print(f"POST Data: {request.POST.dict()}")
        
        # Extract fields using .get()
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '')
        category_id = request.POST.get('category')
        is_featured = 'is_featured' in request.POST
        
        # Validate required fields
        if not title:
            context = {'error': 'Title is required'}
            return render(request, 'form.html', context)
        
        # Validate ForeignKey ID
        if category_id:
            try:
                category_id = int(category_id)
                Category.objects.get(id=category_id)
            except (ValueError, Category.DoesNotExist):
                context = {'error': 'Invalid category selected'}
                return render(request, 'form.html', context)
        else:
            category_id = None
        
        # Create or update object
        item = Item.objects.create(
            title=title,
            description=description,
            category_id=category_id,
            is_featured=is_featured,
            user=request.user
        )
        
        print(f"✓ Item saved. ID: {item.id}")
        return redirect('item_detail', pk=item.id)
    
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        print(traceback.format_exc())
        context = {'error': f'Error saving item: {str(e)}'}
        return render(request, 'form.html', context)
```

---

## Common Field Type Mappings

| Model Field | HTML Input Type | Required Validation |
|------------|-----------------|-------------------|
| CharField | `<input type="text">` | `if not value` |
| EmailField | `<input type="email">` | Check format |
| IntegerField | `<input type="number">` | `int(value)` |
| BooleanField | `<input type="checkbox">` | `'field' in POST` |
| DateField | `<input type="date">` | Parse date string |
| ForeignKey | `<select>` with IDs | `int(value)` + verify |
| TextField | `<textarea>` | Optional |
| ImageField | `<input type="file">` | Check in FILES |

---

## Debug Checklist When Forms Don't Save

- [ ] Check console for print statements
- [ ] Check "Network" tab in browser Dev Tools for POST request
- [ ] Verify form method is POST not GET
- [ ] Verify form action URL is correct
- [ ] Verify {% csrf_token %} present
- [ ] Check Django admin - is object created?
- [ ] Check database directly: `python manage.py shell`
- [ ] Check for Python syntax errors
- [ ] Check for missing required fields
- [ ] Check for type conversion errors
- [ ] Check for ForeignKey ID mismatches
- [ ] Look for exception in console output

---

## Common Error Messages & Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `KeyError: 'field_name'` | Using `request.POST['field']` instead of `.get()` | Use `.get('field_name', '')` |
| `TypeError: unsupported operand type` | String when expecting int | Convert: `int(value)` |
| `ValidationError: not a valid choice` | Value not in field choices | Validate before assign |
| `IntegrityError: NOT NULL constraint` | Required field is None | Ensure field has value |
| `Foreign key id doesn't exist` | ForeignKey ID invalid | Verify ID exists in DB |
| Silent failure (no error shown) | Missing try/except | Add error handling |
| Form submits but data not saved | Missing `.save()` call | Call `.save()` explicitly |
| Checkbox always False | Wrong checkbox handling | Use `'field' in POST` |

---

## Testing Template

```html
<!-- Test form to verify all features -->
<form method="POST" action="/test/submit/">
    {% csrf_token %}
    
    <h2>Form Test</h2>
    
    {% if error %}
        <div class="alert alert-danger">{{ error }}</div>
    {% endif %}
    
    {% if success %}
        <div class="alert alert-success">{{ success }}</div>
    {% endif %}
    
    <!-- Text -->
    <input type="text" name="text_field" required>
    
    <!-- Number -->
    <input type="number" name="number_field" min="0" max="100">
    
    <!-- Select -->
    <select name="select_field">
        <option value="1">Option 1</option>
        <option value="2">Option 2</option>
    </select>
    
    <!-- Checkbox -->
    <input type="checkbox" name="checkbox_field">
    
    <!-- Submit -->
    <button type="submit">Test Submit</button>
</form>
```

---

## Final Verification Checklist

Before deploying forms:

- [ ] All required fields have validation
- [ ] All ForeignKey fields use select dropdowns
- [ ] All checkboxes use correct detection
- [ ] All forms have {% csrf_token %}
- [ ] All fields use name attributes
- [ ] All POST data uses .get()
- [ ] All saves call .save() explicitly
- [ ] All critical operations have try/except
- [ ] All errors are logged
- [ ] All errors show to user
- [ ] Database verified in admin/shell
- [ ] Tested with missing fields
- [ ] Tested with invalid data
- [ ] Tested with empty strings
- [ ] Tested checkbox checked/unchecked

✅ If all checks pass → Ready for production!

---

## Quick Command Reference

```bash
# Test view directly
python manage.py shell

from django.contrib.auth.models import User
from myapp.models import MyModel

# Create test user
user = User.objects.create_user(username='test', password='test')

# Create test object
obj = MyModel.objects.create(user=user, title='Test')

# Check values
print(obj.title)
print(obj.user.username)

# Update and save
obj.title = 'Updated'
obj.save()

# Verify save worked
obj.refresh_from_db()
print(obj.title)

# Check query
MyModel.objects.filter(title__startswith='Test')
```

---

This is your guide to production-ready Django forms!
