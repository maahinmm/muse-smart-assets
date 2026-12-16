# muse. | Your Creative Workspace

**Create with intention.**

## Project Overview

Muse is an AI-powered creative asset management platform designed for content creators, influencers, designers, and small businesses. It allows users to upload, organize, analyze, and search their creative assets in one place.

The goal of Muse is to help creators spend less time organizing their content and more time creating. The application uses Google Cloud Platform and Vertex AI to provide intelligent media processing and content generation.

## Core Features

- Media uploads for images, PDF documents, and audio files.
- AI-generated media summaries and tags.
- Automated background asset processing.
- Semantic search using vector embeddings.
- Creative asset library.
- Dashboard displaying asset processing statuses.
- PostgreSQL database with pgvector support.

## Additional Services and Commercialization

Beyond the required media services, I designed Muse as a creative workspace with additional features that could support future commercialization.

### Moodboards

Users can create personalized moodboards and organize uploaded assets based on different themes, projects, or creative ideas.

### Caption Studio

Users can generate social media captions and hashtags using Vertex AI. They can describe their content and select a tone that matches their creative style.

### Brand Kit

Users can define their brand name, brand voice, target audience, and brand colors to maintain a consistent brand identity.

### Membership Plans

Muse follows a proposed freemium business model with three membership options.

| Plan | Price | Proposed Features |
|---|---|---|
| The Starter | Free | 20 monthly uploads, basic analysis, one moodboard |
| The Creator | $9/month | 200 monthly uploads, Caption Studio, personal brand kit |
| The Studio | $19/month | 1,000 monthly uploads, advanced search, multiple brand kits |

These plans demonstrate how Muse could eventually become a commercial SaaS platform. Payment processing and subscription limits are not currently implemented.

## Cloud Architecture

The application uses separate services for the frontend application and background AI processing.

1. The user uploads a media asset through the Muse application.
2. The asset is stored in Google Cloud Storage.
3. Asset metadata is stored in PostgreSQL.
4. The background worker processes the uploaded asset using Vertex AI.
5. AI-generated summaries, tags, and text embeddings are stored in the database.
6. Users can view and search their processed assets through the application.

## Technologies Used

- Google Cloud Platform
- Google Cloud Run
- Google Cloud Storage
- Google Cloud SQL
- Google Secret Manager
- Vertex AI
- Gemini
- PostgreSQL
- pgvector
- Python
- Flask
- Docker
- Docker Compose
- GitHub Actions
- HTML, CSS, and JavaScript

## Repository Structure

- `app-processor/`: Main web application and API.
- `ai-worker/`: Background media processing and AI integration.
- `database/`: PostgreSQL database configuration.
- `.github/workflows/`: CI/CD workflow configuration.
- `screenshots/`: Application and cloud deployment evidence.
- `docker-compose.yml`: Local container configuration.
- `.env.example`: Example environment variables.

## Local Setup

Clone the repository:

```bash
git clone https://github.com/maahinmm/muse-smart-assets.git
cd muse-smart-assets
```

Create the environment configuration:

```bash
cp .env.example .env
```

Configure the required environment variables and start the containers:

```bash
docker compose up --build
```

## Google Cloud Deployment

The application is deployed on Google Cloud Run in the us-central1 region.

GCP project: `muse-smart-assets`

Application service: `muse-app`

Background processing service: `muse-worker`

Live application:

[https://muse-app-370155115519.us-central1.run.app](https://muse-app-370155115519.us-central1.run.app?utm_source=chatgpt.com)

The deployed application requires authorized access through Google Cloud IAM.

## Security

The application uses Google Secret Manager for database credentials. Cloud Run authentication restricts access to authorized users. Sensitive environment variables and credentials should not be committed to GitHub.

## Testing and Results

The following features were demonstrated during cloud testing:

- Successful image upload.
- Successful AI-generated image analysis.
- Automatic summary and tag generation.
- Semantic search using a natural language query.
- Successful storage of 768-dimensional text embeddings in PostgreSQL.
- AI-generated captions and hashtags.
- Moodboard creation and asset organization.
- Brand Kit interface.
- Proposed membership plans.

Multimodal embedding support was added to the worker code but requires additional deployment and end-to-end verification.

Application and deployment screenshots are included in the screenshots folder.

## Challenges and Solutions

During deployment, I encountered authentication issues, model availability errors, and database connection issues
