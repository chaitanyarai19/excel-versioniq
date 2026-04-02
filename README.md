# Excel VersionIQ - Excel Version Intelligence

## 📋 Overview

Excel VersionIQ is an AI-powered Excel version tracking and analysis platform that helps teams monitor, compare, and gain insights from Excel file changes over time. Built with FastAPI, it provides RESTful APIs for uploading Excel files, comparing versions, generating AI insights, and time-travel analysis.

## 🎯 Purpose

Excel VersionIQ addresses the challenge of tracking changes in Excel files used for business tracking, reporting, and data management. Traditional version control systems struggle with Excel's binary format and complex structures. This platform:

- **Tracks Version History**: Automatically stores and manages multiple versions of Excel files
- **AI-Powered Analysis**: Uses advanced AI to analyze changes, generate insights, and provide business impact summaries
- **Time Travel**: Allows users to see how data evolved over time periods
- **Intelligent Comparisons**: Highlights differences between versions with contextual explanations

## 🚀 Key Benefits

### For Business Users
- **Change Tracking**: Never lose track of who changed what and when
- **Impact Analysis**: Understand business implications of data changes
- **Trend Discovery**: Identify patterns and anomalies in your data over time
- **Audit Trail**: Maintain compliance with data change history

### For Data Teams
- **Automated Insights**: AI-generated analysis reduces manual review time
- **Version Control**: Proper versioning for Excel files without complex Git workflows
- **API Integration**: Easy integration with existing business intelligence tools
- **Scalable Storage**: Efficient SQLite-based storage with Docker containerization

### For Developers
- **RESTful APIs**: Clean, documented APIs for easy integration
- **Modular Architecture**: Well-structured FastAPI application with clear separation of concerns
- **AI Integration**: Flexible AI service layer supporting multiple providers
- **Docker Ready**: Containerized deployment for consistent environments

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │────│   SQLite DB     │────│   AI Service    │
│                 │    │                 │    │                 │
│ - REST Endpoints│    │ - Excel Versions│    │ - Gemini/OpenAI │
│ - File Upload   │    │ - Metadata      │    │ - Custom API    │
│ - Comparisons   │    │ - JSON Data     │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Docker        │
                    │   Container     │
                    └─────────────────┘
```

## 📚 Features

### Core Features
- **File Upload**: Upload Excel (.xlsx) files with version labels
- **Version Management**: List all versions for a file key
- **Version Comparison**: Compare any two versions with AI-powered summaries
- **Time Travel**: Analyze data evolution over time periods
- **AI Insights**: Generate automated insights from version history
- **Query Interface**: Ask natural language questions about your data

### Technical Features
- **Async Operations**: FastAPI with async database operations
- **Excel Parsing**: Robust parsing of Excel files to structured data
- **Diff Engine**: Intelligent difference detection between versions
- **AI Integration**: Configurable AI service (currently using custom Gemini-compatible API)
- **Health Checks**: Built-in health monitoring
- **Docker Support**: Complete containerization

## 🛠️ Runbook

### Prerequisites
- Docker and Docker Compose installed
- Valid API key for AI service (configured in `.env`)

### Quick Start

1. **Clone and Setup**
   ```bash
   cd /path/to/excel-versioniq
   ```

2. **Configure Environment**
   - Edit `.env` file with your API key:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```

3. **Start the Application**
   ```bash
   docker compose up --build
   ```

4. **Verify Installation**
   - Health Check: `http://localhost:8000/health`
   - API Documentation: `http://localhost:8000/docs`
   - Test AI: `http://localhost:8000/test-api`

### API Endpoints

#### Core Endpoints

**POST /upload**
Upload a new Excel file version
```json
{
  "file": "excel_file.xlsx",
  "file_key": "tracker",
  "version_label": "week1",
  "db": "async_session"
}
```

**GET /versions**
List all versions for a file key
```json
{
  "file_key": "tracker"
}
```

**POST /compare**
Compare two versions with AI analysis
```json
{
  "version_a_id": 1,
  "version_b_id": 2
}
```

**POST /time-travel**
Analyze data evolution over time
```json
{
  "file_key": "tracker",
  "from_label": "week1",
  "to_label": "week8"
}
```

**POST /insights**
Generate AI insights from version history
```json
{
  "file_key": "tracker"
}
```

**POST /query**
Ask natural language questions about data
```json
{
  "question": "What changed in Q4?",
  "context": "version_history_data"
}
```

#### Example Query Questions

**Business Impact Questions:**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What were the biggest budget changes this quarter?", "file_key": "tracker"}'

# Trend analysis
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Are there any concerning downward trends in the data?", "context": "performance metrics"}'

# Anomaly detection
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Which metrics showed unusual spikes or drops?", "context": "KPI dashboard data"}'
```

**Data Quality Questions:**
```bash
# Missing data patterns
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Are there any gaps or missing data points in recent versions?", "context": "data completeness check"}'

# Consistency checks
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Do the totals and subtotals match across all sheets?", "context": "data validation"}'
```

**Change Analysis Questions:**
```bash
# Specific cell changes
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What changed in cell B5 between versions?", "context": "cell-level tracking"}'

# User activity
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Who made the most changes to the budget sheet?", "context": "user activity log"}'

# Time-based analysis
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What changed most frequently in the last month?", "context": "change frequency analysis"}'
```

**Comparative Questions:**
```bash
# Version comparisons
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "How does this month compare to last month?", "context": "monthly comparison"}'

# Benchmarking
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Are we meeting our quarterly targets?", "context": "goal tracking"}'
```

**Predictive Questions:**
```bash
# Forecasting
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Based on current trends, what might happen next quarter?", "context": "trend extrapolation"}'

# Risk assessment
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What risks do you see in the current data patterns?", "context": "risk analysis"}'
```

#### Utility Endpoints

**GET /health**
Health check endpoint
```json
{
  "status": "ok"
}
```

**GET /test-api**
Test AI service connectivity
```json
{
  "result": "AI response..."
}
```

### Testing with Sample Data

The application includes seed data with sample Excel files:

1. **Upload Sample Files**
   - Files are automatically seeded on startup from `seed_data/` directory
   - File key: `tracker`
   - Versions: `week1.xlsx` through `week8.xlsx`

2. **Test Endpoints**
   ```bash
   # Test insights
   curl -X POST http://localhost:8000/insights \
     -H "Content-Type: application/json" \
     -d '{"file_key": "tracker"}'

   # Test time travel
   curl -X POST http://localhost:8000/time-travel \
     -H "Content-Type: application/json" \
     -d '{"file_key": "tracker", "from_label": "week1", "to_label": "week8"}'
   ```

### Configuration

#### Environment Variables
- `GEMINI_API_KEY`: Your AI service API key
- Custom endpoint configured in `gemini_service.py`

#### Docker Configuration
- Port: 8000
- Database: SQLite (persistent volume)
- Health checks: Automatic every 5 seconds

### Troubleshooting

#### Common Issues

**"AI summary unavailable"**
- Check API key in `.env`
- Verify custom endpoint is accessible
- Check Docker logs: `docker compose logs`

**"Not Found" on root**
- Use `/docs` for API documentation
- Use `/health` for health checks

**Upload fails**
- Ensure file is .xlsx format
- Check file size limits
- Verify write permissions

**Database issues**
- Check SQLite volume: `docker volume ls`
- Reset database: `docker compose down -v && docker compose up --build`

#### Logs and Monitoring
```bash
# View application logs
docker compose logs app

# View all logs
docker compose logs

# Follow logs in real-time
docker compose logs -f
```

### Development

#### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
uvicorn app.main:app --reload

# Run tests
python -m pytest
```

#### Code Structure
```
app/
├── main.py              # FastAPI application
├── database.py          # Database models and connections
├── models.py            # Pydantic models
├── seed.py              # Data seeding
├── routes/              # API endpoints
│   ├── upload.py
│   ├── compare.py
│   ├── timetravel.py
│   ├── insights.py
│   └── query.py
└── services/            # Business logic
    ├── excel_parser.py
    ├── diff_engine.py
    └── gemini_service.py
```

### Security Considerations

- API keys stored in environment variables
- Input validation on all endpoints
- File type restrictions (.xlsx only)
- Rate limiting considerations for production
- HTTPS recommended for production deployment

### Performance

- Async database operations
- Efficient Excel parsing
- AI response caching (can be implemented)
- Docker container optimization
- Database indexing on frequently queried fields

### Future Enhancements

- User authentication and authorization
- File versioning with Git integration
- Advanced diff visualization
- Scheduled automated analysis
- Multi-tenant support
- Web-based UI
- Integration with cloud storage (S3, GCS)
- Real-time notifications
- Advanced analytics dashboard

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📞 Support

For questions or issues:
- Check the API documentation at `/docs`
- Review Docker logs for errors
- Test with the `/test-api` endpoint
- Ensure your API key is valid and has proper permissions

---

**Built with ❤️ using FastAPI, SQLAlchemy, and AI-powered insights**