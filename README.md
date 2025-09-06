# 🤖 AI Email Assistant

A production-ready AI-powered email management system that automatically processes support emails, categorizes them by sentiment and urgency, generates context-aware responses using Gemini LLM, and presents everything through an intuitive dashboard.

## 🌟 Features

### Core Features
- **Email Processing**: Automatic Gmail integration with filtering
- **AI Analysis**: Sentiment analysis and priority classification using Gemini
- **Smart Responses**: Context-aware response generation with RAG
- **Real-time Dashboard**: Live updates and analytics
- **Priority Queue**: Intelligent email prioritization
- **Analytics**: Comprehensive metrics and reporting

### Advanced Features
- **Multi-user Support**: User authentication and role management
- **Gmail OAuth2**: Secure Gmail integration
- **Real-time Updates**: WebSocket support for live updates
- **Responsive Design**: Mobile-friendly interface
- **Dark Mode**: Theme switching capability
- **Export Data**: CSV/JSON export functionality

## 🏗️ System Architecture

### Tech Stack
- **Frontend**: React.js with TypeScript, Tailwind CSS, React Query, Zustand
- **Backend**: FastAPI (Python), SQLAlchemy ORM, Pydantic
- **Database**: PostgreSQL (production), SQLite (development)
- **LLM**: Google Gemini Pro API
- **Email Service**: Gmail API with OAuth2
- **Authentication**: JWT tokens
- **Deployment**: Docker containers, Redis for caching

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- Docker and Docker Compose (optional)
- Gmail API credentials
- Google Gemini API key

### Development Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/veerababu1729/ai-email-assistant.git
   cd ai-email-assistant
   ```

2. **Backend setup**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Frontend setup**:
   ```bash
   cd frontend
   npm install --legacy-peer-deps
   ```

4. **Environment configuration**:
   ```bash
   cp backend/env.example backend/.env
   cp frontend/env.example frontend/.env
   # Edit the .env files with your API keys
   ```

5. **Run with Docker** (Recommended):
   ```bash
   docker-compose up --build
   ```

6. **Run without Docker** (Development):
   ```bash
   # Terminal 1 - Backend
   cd backend
   .\venv\Scripts\activate
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   
   # Terminal 2 - Frontend
   cd frontend
   npm start
   ```

### Simple HTML Interface
For quick testing, you can use the simple HTML interface:
- Open `frontend/simple.html` in your browser
- This provides a basic interface to test the backend API

## 📁 Project Structure

```
ai-email-assistant/
├── frontend/                 # React TypeScript frontend
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── hooks/          # Custom React hooks
│   │   ├── services/       # API services
│   │   ├── store/          # Zustand state management
│   │   ├── types/          # TypeScript types
│   │   └── utils/          # Utility functions
│   ├── public/             # Static files
│   ├── package.json
│   └── tailwind.config.js
├── backend/                  # FastAPI Python backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Core configuration
│   │   ├── models/         # Database models
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Business logic
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml       # Docker orchestration
├── deploy.bat              # Windows deployment script
├── deploy.sh               # Linux/Mac deployment script
└── README.md               # This file
```

## 🔑 API Keys Setup

### Gmail API Setup
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Gmail API
4. Create OAuth2 credentials
5. Add to `backend/.env`:
   ```
   GMAIL_CLIENT_ID=your_client_id
   GMAIL_CLIENT_SECRET=your_client_secret
   ```

### Gemini API Setup
1. Go to [Google AI Studio](https://makersuite.google.com/)
2. Create API key
3. Add to `backend/.env`:
   ```
   GEMINI_API_KEY=your_api_key
   ```

## 🌐 Access Points

Once running, you can access:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Simple Interface**: Open `frontend/simple.html` in browser

## 🔧 Environment Variables

### Backend (.env)
```bash
# Database
DATABASE_URL=sqlite:///./ai_email_assistant.db

# Security
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# APIs
GMAIL_CLIENT_ID=your-gmail-client-id
GMAIL_CLIENT_SECRET=your-gmail-client-secret
GEMINI_API_KEY=your-gemini-api-key

# Redis
REDIS_URL=redis://localhost:6379
```

### Frontend (.env)
```bash
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_WS_URL=ws://localhost:8000/ws
```

## 🚀 Deployment

### Using Docker (Recommended)
```bash
# Windows
.\deploy.bat deploy

# Linux/Mac
./deploy.sh deploy
```

### Manual Deployment
1. Set up production database (PostgreSQL)
2. Configure environment variables
3. Build and deploy with Docker
4. Set up reverse proxy (nginx)
5. Configure SSL certificates

## 📊 Success Metrics

- Email processing accuracy: >95%
- Response generation quality: >90% user approval
- Dashboard load time: <2 seconds
- Email classification accuracy: >92%
- System uptime: >99.5%
- Average response time: <30 seconds

## 🔐 Security

- OAuth2 with Gmail API
- JWT token authentication
- CORS configuration
- Input validation with Pydantic
- SQL injection prevention
- XSS protection
- Rate limiting per user

## 🧪 Testing

- Unit tests for all services (pytest)
- Integration tests for API endpoints
- Frontend component testing (React Testing Library)
- E2E testing for critical workflows

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details

## 🆘 Support

For support and questions:
- Create an issue on GitHub
- Check the documentation
- Contact the development team

## 🔄 Changelog

### v1.0.0
- Initial release
- Core email processing functionality
- AI-powered analysis and responses
- Dashboard and analytics
- Gmail integration
- User authentication
- Docker deployment support
- Simple HTML interface for testing

---

**Made with ❤️ by [veerababu1729](https://github.com/veerababu1729)**