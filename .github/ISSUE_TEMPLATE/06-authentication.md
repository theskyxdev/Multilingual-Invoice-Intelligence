---
name: 🔐 User Authentication & Multi-tenancy
about: Add JWT authentication and multi-user support
title: "Implement user authentication and multi-user support"
labels: enhancement, security, priority-high
assignees: ''
---

## 📋 Description

Add user authentication (login/signup) and multi-tenancy so multiple shop owners can use the same deployment while keeping their data isolated.

## 🔍 Current Limitation

- No authentication - anyone can access all invoices
- Single-user design - no data isolation
- Not production-ready for SaaS deployment
- Can't link invoices to specific users

## 💡 Proposed Solution

### Authentication System

**JWT-based authentication:**
- Stateless tokens (no server-side sessions)
- Refresh token rotation for security
- Email/password + OAuth (Google, Microsoft)

### Database Changes

**Add `users` table:**
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    email_verified BOOLEAN DEFAULT FALSE
);
```

**Add `user_id` to existing tables:**
```sql
ALTER TABLE bills ADD COLUMN user_id INTEGER REFERENCES users(id);
-- All queries must filter by user_id
```

### Features

1. **Signup**
   - Email + password validation
   - Send verification email
   - Create user account

2. **Login**
   - Email/password authentication
   - Issue JWT access token (15 min expiry)
   - Issue refresh token (7 day expiry)
   - Return user profile

3. **Email Verification**
   - Send verification link on signup
   - Verify token and activate account
   - Resend verification email

4. **Password Reset**
   - Request reset link via email
   - Verify reset token
   - Update password

5. **OAuth Integration** (optional)
   - Login with Google
   - Login with Microsoft
   - Link OAuth accounts to existing users

6. **Multi-tenancy**
   - Row-level security (filter by user_id)
   - User can only see their own invoices
   - Admin role for system-wide access

## 🛠️ Implementation Steps

### Backend (FastAPI)

1. **User Model & Schema** (1 day)
   ```python
   # models.py
   class User(Base):
       __tablename__ = "users"
       id = Column(Integer, primary_key=True)
       email = Column(String(255), unique=True, nullable=False)
       password_hash = Column(String(255), nullable=False)
       full_name = Column(String(255))
       is_active = Column(Boolean, default=True)
       
   # schemas.py
   class UserCreate(BaseModel):
       email: EmailStr
       password: str
       full_name: str
       
   class UserLogin(BaseModel):
       email: EmailStr
       password: str
   ```

2. **Password Hashing** (1 day)
   ```python
   from passlib.context import CryptContext
   
   pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
   
   def hash_password(password: str) -> str:
       return pwd_context.hash(password)
       
   def verify_password(plain: str, hashed: str) -> bool:
       return pwd_context.verify(plain, hashed)
   ```

3. **JWT Token Generation** (1 day)
   ```python
   from jose import jwt
   from datetime import datetime, timedelta
   
   SECRET_KEY = os.getenv("SECRET_KEY")
   ALGORITHM = "HS256"
   
   def create_access_token(user_id: int) -> str:
       expire = datetime.utcnow() + timedelta(minutes=15)
       payload = {"sub": str(user_id), "exp": expire}
       return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
   ```

4. **Auth Endpoints** (2 days)
   ```python
   # routers/auth.py
   
   @router.post("/signup")
   async def signup(user: UserCreate, db: Session):
       # Check if email exists
       # Hash password
       # Create user
       # Send verification email
       # Return tokens
   
   @router.post("/login")
   async def login(credentials: UserLogin, db: Session):
       # Verify email + password
       # Generate JWT tokens
       # Return access + refresh tokens
   
   @router.post("/refresh")
   async def refresh(refresh_token: str):
       # Verify refresh token
       # Issue new access token
   
   @router.post("/forgot-password")
   async def forgot_password(email: str):
       # Send reset link
   
   @router.post("/reset-password")
   async def reset_password(token: str, new_password: str):
       # Verify token & update password
   ```

5. **Protected Routes** (1 day)
   ```python
   from fastapi import Depends, HTTPException
   from fastapi.security import HTTPBearer
   
   security = HTTPBearer()
   
   async def get_current_user(
       token: str = Depends(security),
       db: Session = Depends(get_db)
   ) -> User:
       try:
           payload = jwt.decode(token.credentials, SECRET_KEY, algorithms=[ALGORITHM])
           user_id = int(payload["sub"])
           user = db.query(User).filter(User.id == user_id).first()
           if not user:
               raise HTTPException(401, "Invalid token")
           return user
       except JWTError:
           raise HTTPException(401, "Invalid token")
   
   # Use in routes:
   @router.get("/bills")
   async def get_bills(
       current_user: User = Depends(get_current_user),
       db: Session = Depends(get_db)
   ):
       bills = db.query(Bill).filter(Bill.user_id == current_user.id).all()
       return bills
   ```

### Frontend (React)

1. **Auth Context** (1 day)
   ```typescript
   const AuthContext = createContext<AuthState | null>(null);
   
   export function AuthProvider({ children }) {
       const [user, setUser] = useState(null);
       const [token, setToken] = useState(localStorage.getItem("token"));
       
       const login = async (email, password) => {
           const res = await api.post("/auth/login", { email, password });
           setToken(res.data.access_token);
           setUser(res.data.user);
           localStorage.setItem("token", res.data.access_token);
       };
       
       const logout = () => {
           setToken(null);
           setUser(null);
           localStorage.removeItem("token");
       };
       
       return (
           <AuthContext.Provider value={{ user, token, login, logout }}>
               {children}
           </AuthContext.Provider>
       );
   }
   ```

2. **Login/Signup Pages** (2 days)
   - Login form with email/password
   - Signup form with validation
   - Forgot password flow
   - Email verification page

3. **Protected Routes** (1 day)
   ```typescript
   function PrivateRoute({ children }) {
       const { token } = useAuth();
       return token ? children : <Navigate to="/login" />;
   }
   ```

4. **Axios Interceptor** (1 day)
   ```typescript
   api.interceptors.request.use((config) => {
       const token = localStorage.getItem("token");
       if (token) {
           config.headers.Authorization = `Bearer ${token}`;
       }
       return config;
   });
   
   api.interceptors.response.use(
       (response) => response,
       async (error) => {
           if (error.response?.status === 401) {
               // Try refresh token
               // If refresh fails, logout
           }
           return Promise.reject(error);
       }
   );
   ```

## 📚 Tech Stack Additions

**Backend:**
- `passlib[bcrypt]` - Password hashing
- `python-jose[cryptography]` - JWT tokens
- `python-multipart` - Form data
- `email-validator` - Email validation

**Frontend:**
- `react-hook-form` - Form management
- `zod` - Schema validation

## 📊 Success Metrics

- Secure password storage (bcrypt, 12+ rounds)
- JWT tokens expire after 15 minutes
- Refresh token rotation prevents reuse attacks
- Row-level security (users can't access others' data)
- Email verification rate > 80%

## ⏱️ Effort Estimate

**Total: 2 weeks**
- Backend auth system: 1 week
- Frontend UI & integration: 1 week

## 🔒 Security Checklist

- [ ] Passwords hashed with bcrypt (cost factor 12)
- [ ] JWT tokens signed with strong secret (256-bit)
- [ ] Access tokens expire after 15 minutes
- [ ] Refresh tokens rotate on use
- [ ] Email verification required
- [ ] Rate limiting on auth endpoints (10 req/min)
- [ ] HTTPS required in production
- [ ] CORS configured properly
- [ ] SQL injection prevented (use ORMs)
- [ ] XSS prevented (React auto-escapes)
- [ ] CSRF tokens for state-changing operations

## 🔗 Related Issues

- #3 (Email integration - link emails to users)
- #5 (Mobile app - mobile login)
- #4 (PostgreSQL - better for multi-tenancy)
