# Docker Setup Guide

This guide explains how to run the Testimony Search platform using Docker.

## Prerequisites

- Docker and Docker Compose installed
- Environment variables configured (see `.env.example`)

## Quick Start

1. **Create a `.env` file** in the project root with your API keys:
   ```bash
   cp .env.example .env
   # Edit .env with your actual API keys
   ```

2. **Build and start all services**:
   ```bash
   docker-compose up --build
   ```

3. **Access the application**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Services

The platform consists of three services:

1. **db** - PostgreSQL database (port 5432)
2. **backend** - FastAPI backend (port 8000)
3. **frontend** - React frontend served by nginx (port 3000)

## Environment Variables

Required environment variables (set in `.env` file):

- `GOOGLE_API_KEY` - Google Gemini API key
- `PINECONE_API_KEY` - Pinecone API key
- `PINECONE_INDEX_NAME` - Pinecone index name
- `GOVINFO_API_KEY` - GovInfo API key

## Database Initialization

The database is automatically initialized on first startup. The backend will:
- Create all necessary tables
- Seed initial data (congresses, committees)

## Development Mode

For development with hot-reload:

```bash
# Backend has volume mounts for live code changes
docker-compose up
```

The backend will automatically reload when you change Python files.

## Production Build

For production deployment:

```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

The production override:
- Removes development volume mounts
- Uses multiple workers for better performance
- Disables hot-reload

Additional production considerations:
1. Set up proper environment variable management (use secrets management)
2. Configure reverse proxy (nginx/traefik) for SSL/TLS
3. Set up monitoring and logging
4. Use Docker secrets for sensitive data
5. Configure proper CORS settings for your domain

## Useful Commands

```bash
# Start services in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Stop and remove volumes (clears database)
docker-compose down -v

# Rebuild specific service
docker-compose build backend

# Access backend container shell
docker-compose exec backend bash

# View database
docker-compose exec db psql -U testimony -d testimony_search
```

## Troubleshooting

### Database connection issues
- Ensure the database service is healthy before backend starts
- Check database logs: `docker-compose logs db`

### API key errors
- Verify all API keys are set in `.env` file
- Check backend logs: `docker-compose logs backend`

### Frontend can't connect to backend
- Ensure `REACT_APP_API_URL` is set correctly in docker-compose.yml
- Check CORS settings in backend if accessing from different domain

