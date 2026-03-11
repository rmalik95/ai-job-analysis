# AutoApply AI Agent Frontend

A modern, elegant web interface for the AutoApply AI Agent system built with React, TypeScript, and Tailwind CSS.

## 🎨 Design Theme: Neon Cyberpunk

- **Dark Mode**: Deep dark backgrounds with cyberpunk aesthetics
- **Glassmorphism**: Frosted glass effect cards with subtle transparency
- **Neon Gradients**: Vibrant blue, purple, pink, and cyan color palette
- **Smooth Animations**: Fluid transitions and hover effects
- **Minimalist**: Clean, uncluttered interface with focus on content

## 🚀 Features

### 1. **Dashboard**
- Overview of job application statistics
- Total jobs scraped, applications submitted, high-match jobs
- Average match score with visual progress bar
- Jobs breakdown by source (Reed, LinkedIn, Indeed, Totaljobs)
- Recent activity feed with real-time updates

### 2. **Agent Analytics**
- Comprehensive agent performance metrics
- Total runs, success rate, average runtime
- API usage tracking (calls, tokens, costs)
- Interactive charts (Pie, Bar, Line) using Recharts
- Tools usage breakdown
- API costs analysis per service
- Recent runs history with detailed stats

### 3. **Job Search**
- Intuitive job search interface
- Customizable search parameters (keywords, location, CV path)
- Options for document generation and email notifications
- Real-time progress tracking via WebSocket
- Step-by-step visual feedback during agent execution
- How it works guide

### 4. **Applications**
- Comprehensive job application management
- Filterable job list (by status, match score, search query)
- Dual-pane interface: list view + detailed view
- Match score visualization with color coding
- Status management (pending, shortlisted, applied, rejected)
- Quick actions (view posting, mark applied, view documents)
- Full job description display

## 🛠️ Tech Stack

- **React 18** - Modern UI library
- **TypeScript** - Type-safe development
- **Vite** - Fast build tool and dev server
- **Tailwind CSS** - Utility-first styling
- **Recharts** - Interactive data visualization
- **Lucide React** - Beautiful icon library
- **Axios** - HTTP client
- **React Router** - Client-side routing
- **WebSocket** - Real-time updates

## 📦 Installation

### Prerequisites

- Node.js 18+ and npm
- Backend API server running on port 8000

### Setup

1. **Install dependencies:**
```bash
cd frontend
npm install
```

2. **Configure environment:**
```bash
cp .env.example .env
# Edit .env if needed (default: http://localhost:8000)
```

3. **Start development server:**
```bash
npm run dev
```

The app will be available at `http://localhost:3000`

## 🔧 Development

```bash
# Development mode with hot reload
npm run dev

# Type checking
npm run lint

# Build for production
npm run build

# Preview production build
npm run preview
```

## 🏗️ Project Structure

```
frontend/
├── src/
│   ├── api/
│   │   └── client.ts          # API client with TypeScript types
│   ├── components/
│   │   └── Layout.tsx         # Main layout with sidebar navigation
│   ├── lib/
│   │   └── utils.ts           # Utility functions
│   ├── pages/
│   │   ├── Dashboard.tsx      # Main dashboard
│   │   ├── AgentAnalytics.tsx # Analytics & stats
│   │   ├── JobSearch.tsx      # Job search interface
│   │   └── Applications.tsx   # Application management
│   ├── App.tsx                # Root component with routing
│   ├── main.tsx               # Entry point
│   └── index.css              # Global styles + Tailwind
├── index.html
├── package.json
├── tsconfig.json
├── tailwind.config.js
├── vite.config.ts
└── README.md
```

## 🎯 Key Features Implemented

### Real-time Updates
- WebSocket connection for live progress tracking
- Background job execution with status updates
- Automatic UI refresh when jobs complete

### Responsive Design
- Mobile-first approach
- Adaptive layouts for all screen sizes
- Collapsible sidebar for mobile devices

### Data Visualization
- Pie charts for success rate distribution
- Bar charts for tools usage
- Progress bars for match scores
- Color-coded badges for statuses

### User Experience
- Smooth animations and transitions
- Loading states and skeleton screens
- Error handling with user-friendly messages
- Keyboard shortcuts support
- Custom scrollbars matching theme

## 🔌 API Integration

The frontend communicates with the FastAPI backend via:

- **REST API**: CRUD operations for jobs, runs, stats
- **WebSocket**: Real-time progress updates during job searches
- **Automatic reconnection**: Fallback polling if WebSocket fails

API client is fully typed with TypeScript interfaces matching backend models.

## 🎨 Theming

Custom Tailwind configuration with:
- Extended color palette (cyber, neon, dark)
- Custom animations (glow, float, pulse-slow, shimmer)
- Glassmorphism utilities
- Gradient text effects
- Custom scrollbar styling

## 📱 Screenshots

_Note: Add screenshots here after deployment_

## 🚀 Deployment

### Build for Production

```bash
npm run build
```

This creates an optimized build in the `dist/` folder.

### Deploy Options

1. **Static Hosting** (Vercel, Netlify, GitHub Pages):
   - Deploy the `dist` folder
   - Configure environment variables for API URL

2. **Docker**:
   - Create Dockerfile with nginx to serve static files
   - Configure reverse proxy for API

3. **With Backend**:
   - Serve frontend from FastAPI using `StaticFiles`

## 🔐 Security

- Environment variables for sensitive configuration
- CORS configured for specific origins
- No API keys stored in frontend
- Secure WebSocket connections (WSS in production)

## 🐛 Troubleshooting

### WebSocket Connection Issues
- Ensure backend is running on port 8000
- Check CORS settings in backend
- In production, use WSS instead of WS

### API Connection Errors
- Verify `VITE_API_URL` in `.env`
- Check if backend server is accessible
- Review browser console for CORS errors

### Build Errors
- Clear `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Update Node.js to version 18+
- Check for TypeScript errors: `npm run lint`

## 📄 License

Same as the main AutoApply AI Agent project.

---

**Built with ❤️ using React + TypeScript + Tailwind CSS**
