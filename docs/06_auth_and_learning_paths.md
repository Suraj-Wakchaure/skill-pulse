# 📘 SkillPulse Documentation: Step 6 — User Authentication (JWT) & Learning Paths

This document details the stateless JWT authentication system, relational user data modeling in PostgreSQL, and the `LearningPath` CRUD management engine built with Django REST Framework's `ModelViewSet`.

---

## 1. Authentication Architecture (JWT vs Sessions)

SkillPulse uses a **Decoupled Client-Server Architecture** (React frontend + Django REST API backend). 

### Why Stateless JWT instead of Traditional Sessions?
* **Traditional Sessions:** Store session IDs in a server-side database (e.g. `django_session` table or Redis). Every incoming HTTP request must query the database to verify if the session is valid, creating a bottleneck as user traffic grows. Cross-Origin Resource Sharing (CORS) also complicates cookie handling across decoupled domains.
* **JSON Web Tokens (JWT):** **Stateless**. The server stores no active session state in PostgreSQL. Instead, the user claims and expiry are cryptographically signed using Django's `SECRET_KEY`. Any backend worker or microservice can verify the signature mathematically in $< 0.1\text{ ms}$ without querying the database.

### The Two-Token Pattern (OAuth 2.0 / RFC 6750):
1. **Access Token (`access`):** Short-lived (valid for 1 day in dev), passed with every authenticated request in the HTTP header:
   ```http
   Authorization: Bearer <access_token>
   ```
2. **Refresh Token (`refresh`):** Longer-lived (valid for 7 days), securely stored and used to obtain a fresh access token via `/api/auth/token/refresh/` without prompting the user to log in again.

### Password Security:
Passwords are never stored in plain text. Django hashes them using **PBKDF2 (Password-Based Key Derivation Function 2)** with a **SHA-256** hash, utilizing per-user cryptographic salts and thousands of hashing iterations.

---

## 2. Authentication API Specifications

### A. User Registration: `POST /api/auth/signup/`
* **Permission:** `AllowAny`
* **Controller:** `accounts.views.signup_api`
* **Logic:** Normalizes email to lowercase, validates minimum password length ($\ge 6$ characters), creates user via `User.objects.create_user()`, and immediately issues JWT tokens.

#### Request Payload:
```json
{
  "name": "Suraj Wakchaure",
  "email": "suraj@skillpulse.com",
  "password": "Password123"
}
```

#### Response (`HTTP 201 Created`):
```json
{
  "success": true,
  "message": "Account created successfully!",
  "tokens": {
    "refresh": "eyJhbGciOiJIUzI1NiIs...",
    "access": "eyJhbGciOiJIUzI1NiIs..."
  },
  "user": {
    "id": 1,
    "name": "Suraj Wakchaure",
    "email": "suraj@skillpulse.com"
  }
}
```

---

### B. User Login: `POST /api/auth/login/`
* **Permission:** `AllowAny`
* **Controller:** `accounts.views.login_api`
* **Logic:** Authenticates credentials using Django's `authenticate(username=email, password=password)` and returns fresh access and refresh tokens.

#### Request Payload:
```json
{
  "email": "suraj@skillpulse.com",
  "password": "Password123"
}
```

#### Response (`HTTP 200 OK`):
```json
{
  "success": true,
  "message": "Login Successful!",
  "tokens": {
    "refresh": "eyJhbGciOiJIUzI1NiIs...",
    "access": "eyJhbGciOiJIUzI1NiIs..."
  },
  "user": {
    "id": 1,
    "name": "Suraj Wakchaure",
    "email": "suraj@skillpulse.com"
  }
}
```

---

### C. Verify Active Profile: `GET /api/auth/me/`
* **Permission:** `IsAuthenticated`
* **Controller:** `accounts.views.me_api`
* **Header Required:** `Authorization: Bearer <access_token>`
* **Behavior:** SimpleJWT intercepts the header, verifies the signature, and attaches `request.user`. Returns `HTTP 200 OK` with user details (or `401 Unauthorized` if token is missing or expired).

---

### D. Token Refresh: `POST /api/auth/token/refresh/`
* **Permission:** `AllowAny`
* **Controller:** `rest_framework_simplejwt.views.TokenRefreshView`
* **Payload:** `{ "refresh": "<refresh_token>" }`
* **Response (`HTTP 200 OK`):** `{ "access": "<new_access_token>" }`

---

## 3. Learning Path Data Modeling (`LearningPath`)

Located in `backend/accounts/models.py`:

```python
class LearningPath(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='learning_paths')
    target_role = models.CharField(max_length=255)
    progress = models.IntegerField(default=0)  # 0 to 100%
    steps = models.JSONField(default=list)     # Dynamic checklist steps
    completed_steps = models.JSONField(default=list, blank=True)  # IDs of completed steps e.g. [1, 2]
    ai_roadmap = models.TextField(blank=True, null=True)          # Full Markdown AI career plan
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
```

### Relational Schema Highlights:
* **One-to-Many Relationship:** A single user can track multiple career paths (e.g. *Full Stack Developer*, *DevOps Engineer*). `on_delete=models.CASCADE` guarantees relational integrity (deleting a user removes their paths).
* **Native PostgreSQL JSONB (`steps` & `completed_steps`):** Stores dynamic interactive roadmap steps and completed ID lists directly as structured JSON, eliminating the need for rigid intermediate tables.

---

## 4. `ModelViewSet` vs Function-Based Views (CRUD Architecture)

Instead of manually writing 5 separate view functions (`list`, `retrieve`, `create`, `update`, `destroy`), we utilized DRF's **`viewsets.ModelViewSet`**.

### Core Architecture (`accounts/views.py`):
```python
class LearningPathViewSet(viewsets.ModelViewSet):
    serializer_class = LearningPathSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Multi-Tenant Security: Scopes records strictly to the logged-in user
        return self.request.user.learning_paths.all()

    def perform_create(self, serializer):
        user = self.request.user
        
        # Enforce max 3 paths limit
        if user.learning_paths.count() >= 3:
            raise serializers.ValidationError("You can only have up to 3 learning paths.")
        
        # Build dynamic 5-step checklist from missing_skills
        missing_skills = self.request.data.get('missing_skills', [])
        steps = []
        for index, item in enumerate(missing_skills[:5], 1):
            skill = item.get('skill', '')
            priority = item.get('priority', 'HIGH')
            duration = item.get('estimated_time', '4-6 weeks')

            steps.append({
                'id': index,
                'title': f"Master {skill}",
                'description': f"Priority: {priority}. Timeline: {duration}.",
                'skills': [skill],
                'status': 'active' if index == 1 else 'locked',
                'duration': duration
            })
        
        # Securely inject user and steps on server side
        serializer.save(user=user, steps=steps)

    @action(detail=True, methods=['put'])
    def progress(self, request, pk=None):
        """Custom endpoint: PUT /api/paths/{id}/progress/"""
        path = self.get_object()
        completed_steps = request.data.get('completed_steps', [])
        progress = request.data.get('progress', 0)

        for step in path.steps:
            if step['id'] in completed_steps:
                step['status'] = 'completed'
            elif step['id'] == (max(completed_steps, default=0) + 1):
                step['status'] = 'active'
            else:
                step['status'] = 'locked'

        path.completed_steps = completed_steps
        path.progress = progress
        path.save(update_fields=['steps', 'completed_steps', 'progress', 'updated_at'])

        return Response({
            "success": True, 
            "progress": path.progress,
            "completed_steps": path.completed_steps
        })
```

### Key Engineering Safeguards Applied:
1. **Multi-Tenant Data Isolation (`get_queryset`):** Prevents horizontal privilege escalation. A user can **never** view, edit, or delete another user's learning path.
2. **Server-Side Ownership Injection (`perform_create`):** The client never passes `user_id`. The server extracts identity from the cryptographically verified JWT token (`self.request.user`) and saves it.
3. **Database Column Optimization (`update_fields`):** When updating step progress, only `['steps', 'completed_steps', 'progress', 'updated_at']` are written in SQL, avoiding full-row locking.

---

## 5. Live Verified Learning Path Routes

When registered with DRF's `DefaultRouter`, the following endpoints are live under `/api/`:

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/paths/` | List all learning paths belonging to the authenticated user |
| `POST` | `/api/paths/` | Create a new learning path with dynamic steps (max 3 limit) |
| `GET` | `/api/paths/{id}/` | Retrieve a specific learning path by ID |
| `DELETE` | `/api/paths/{id}/` | Delete a learning path |
| `PUT` | `/api/paths/{id}/progress/` | Custom action: Mark step complete and recalculate progress % |

---

## 6. MCA Defense & Viva Interview Preparation

* **Q: Why use JWT instead of standard Django session cookies?**
  * **Answer:** *Our React frontend and Django backend run on separate domains and servers. Browser cookie policies (SameSite, Safari ITP) restrict cross-domain cookies. Stateless JWT tokens sent in the `Authorization: Bearer` header eliminate CORS cookie hurdles and scale horizontally without central Redis session lookups.*
* **Q: What happens if a malicious user alters their user ID in the JWT payload?**
  * **Answer:** *The cryptographic signature will fail to verify against the backend's secret key (`SECRET_KEY`). DRF immediately rejects the request with HTTP 401 Unauthorized.*
* **Q: Why use `ModelViewSet` over Function-Based Views (FBVs)?**
  * **Answer:** *For database resources requiring standard CRUD, `ModelViewSet` reduces boilerplate, enforces uniform REST conventions, simplifies URL routing via `DefaultRouter`, and consolidates permissions and scoping into a single class.*
