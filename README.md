# Google Ads CLI Demo

A powerful CLI demonstration tool for Google Ads management using AI agents. This tool showcases how natural language commands can be processed, executed through an AI agent, and verified with comprehensive logging and rollback capabilities.

## 🚀 Features

- **CLI Demo Interface**: Process natural language commands through a command-line interface
- **AI-Powered Agent**: Uses OpenAI API for intelligent command interpretation and execution
- **Comprehensive Logging**: All operations logged with timestamps and rollback instructions
- **Idempotency Checks**: Prevents duplicate operations with intelligent verification
- **Rollback Support**: Detailed rollback instructions for all operations
- **Real-time Verification**: Confirms operations were completed successfully
- **Google Ads API Integration**: Direct integration with Google Ads API for real operations

## 📋 Prerequisites

- Python 3.9 or higher
- Google Ads API access
- Google Cloud Project with OAuth2 credentials
- OpenAI API key for AI functionality

## 🛠 Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd leo
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   ```bash
   cp env.example .env
   # Edit .env with your credentials
   ```

## 🔧 Configuration

### 1. Google Ads API Setup

1. **Get Developer Token**:
   - Visit [Google Ads API Center](https://ads.google.com/intl/en/home/tools/ads-api/)
   - Apply for API access and get your developer token

2. **Create OAuth2 Credentials**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable Google Ads API
   - Create OAuth2 credentials (Desktop Application)
   - Download the client secrets JSON file

3. **Generate Refresh Token**:
   ```bash
   python -m google.ads.googleads.examples.authentication.generate_user_credentials \
     --client_secrets_path=path/to/client_secrets.json
   ```

### 2. Environment Variables

Update your `.env` file with the following:

```env
# Google Ads API Configuration
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token
GOOGLE_ADS_CUSTOMER_ID=your_customer_id

# OAuth2 Credentials
CLIENT_ID=your_client_id
CLIENT_SECRET=your_client_secret
GOOGLE_REFRESH_TOKEN=your_refresh_token

# OpenAI API Key
OPENAI_API_KEY=your_openai_api_key

# Environment
ENVIRONMENT=development
```

### 3. Get OpenAI API Key

1. Visit [OpenAI Platform](https://platform.openai.com/)
2. Create an account or sign in
3. Go to API Keys section
4. Create a new API key
5. Add it to your `.env` file

## 🚀 Usage

### CLI Demo Mode

Run the CLI demo with a natural language command:

```bash
python cli_demo.py "Create a new campaign called 'Holiday Sale' with a $100 daily budget"
```

### Available Demo Commands

The CLI demo supports various Google Ads operations:

- **Campaign Management**:
  - `"Create a new campaign called 'Holiday Sale' with a $100 daily budget"`
  - `"List all campaigns"`
  - `"Pause the campaign named 'Holiday Sale'"`
  - `"Enable the campaign with ID 123456789"`

- **Ad Group Operations**:
  - `"Create an ad group called 'Winter Products' in the Holiday Sale campaign"`
  - `"Add negative keywords 'cheap, free' to the Winter Products ad group"`

- **Campaign Optimization**:
  - `"Optimize the Holiday Sale campaign for better performance"`
  - `"Increase the budget for Holiday Sale campaign to $150"`

### Logging and Rollback

All operations are logged to `cli_operations.log` with:
- Timestamp of operation
- Command executed
- Agent response
- Operation result
- Detailed rollback instructions

Example log entry:
```
2024-01-15 10:30:45 - COMMAND: Create a new campaign called 'Holiday Sale' with a $100 daily budget
2024-01-15 10:30:50 - AGENT RESPONSE: Creating new search campaign...
2024-01-15 10:30:55 - OPERATION RESULT: SUCCESS - Campaign created with ID 987654321
2024-01-15 10:30:55 - ROLLBACK: To undo this operation, run: python cli_demo.py "Pause campaign with ID 987654321"
```

## 🔧 Available Operations

The CLI demo supports the following Google Ads operations through natural language:

1. **Campaign Management**:
   - Create new campaigns with budgets and targeting
   - List and filter existing campaigns
   - Pause, enable, and update campaigns
   - Optimize campaign performance

2. **Ad Group Operations**:
   - Create ad groups within campaigns
   - Add negative keywords to ad groups
   - Manage ad group settings

3. **Performance Optimization**:
   - Analyze campaign performance
   - Suggest optimization strategies
   - Implement recommended changes

## 📁 Project Structure

```
leo/
├── cli_demo.py              # Main CLI demo script
├── tools/
│   └── tool_registry.py     # Tool registry for agent operations
├── env.example              # Environment variables template
├── requirements.txt         # Python dependencies
├── plan.md                  # Project planning document
├── README.md                # This file
├── CLI_DEMO_RESULTS.md      # Demo results and examples
├── README_CLI_DEMO.md       # Detailed CLI demo documentation
└── cli_operations.log       # Operation logging (generated)
```

## 🧪 Development and Testing

### Running Demo Commands

Test the CLI demo with various commands:

```bash
# Simple campaign creation
python cli_demo.py "Create a campaign called 'Test Campaign' with $50 budget"

# List operations
python cli_demo.py "Show me all my campaigns"

# Complex operations
python cli_demo.py "Create an ad group called 'Premium Products' in campaign 'Holiday Sale' and add negative keywords 'cheap, discount'"
```

### Viewing Operation Logs

Check the operation log file:
```bash
cat cli_operations.log
```

### Idempotency Testing

The CLI demo includes idempotency checks. Running the same command twice will:
1. Detect the duplicate operation
2. Skip execution
3. Log the idempotency check
4. Return the previous result

### Adding New Functionality

To extend the CLI demo:

1. **Add new tools** to `tools/tool_registry.py`
2. **Update the agent** prompt to handle new operations
3. **Test thoroughly** with various command variations
4. **Document** new capabilities in this README

## 📚 CLI Demo Capabilities

Currently implemented and tested:
- ✅ **Campaign Management**: Create, list, update, pause, enable campaigns with budget specification
- ✅ **Ad Group Management**: Create ad groups within campaigns, manage ad group settings
- ✅ **Keyword Management**: Add negative keywords to ad groups, keyword targeting
- ✅ **Budget Management**: Set and modify campaign budgets through natural language
- ✅ **Campaign Optimization**: Performance analysis and optimization recommendations
- ✅ **Comprehensive Logging**: All operations logged with timestamps and rollback instructions
- ✅ **Idempotency Checks**: Prevents duplicate operations with intelligent verification
- ✅ **Rollback Support**: Detailed rollback instructions for all operations
- ✅ **Real-time Verification**: Confirms operations were completed successfully

Advanced Demo Features:
- ✅ **Natural Language Processing**: Complex command interpretation
- ✅ **Multi-step Operations**: Handle compound commands (e.g., "create campaign and add ad group")
- ✅ **Error Recovery**: Intelligent error handling and user guidance
- ✅ **Operation History**: Complete audit trail of all actions
- ✅ **Contextual Responses**: Agent provides relevant business insights

## 🔒 Security

- Never commit your `.env` file
- Keep your API credentials secure
- Use environment-specific configurations
- Follow Google Ads API usage policies

## 📝 Troubleshooting

### Common Issues

1. **"Command not recognized" errors**:
   - Ensure your command is in natural language
   - Check that the OpenAI API key is correctly set
   - Review the operation logs for details

2. **Authentication errors**:
   - Verify your Google Ads developer token
   - Check OAuth2 credentials in `.env` file
   - Ensure refresh token is valid and not expired

3. **"Operation failed" errors**:
   - Check the detailed error in `cli_operations.log`
   - Verify customer ID format (10 digits, no dashes)
   - Ensure you have appropriate permissions

4. **Idempotency conflicts**:
   - Review existing operations in the log
   - Use different campaign/ad group names
   - Check for duplicate operations

### Logging and Debugging

All operations are logged to `cli_operations.log` with:
- Full command text
- Agent processing details
- API responses
- Error messages
- Rollback instructions

To view recent operations:
```bash
tail -20 cli_operations.log
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- OpenAI for the GPT API that powers the intelligent agent
- Google Ads API team for the comprehensive advertising API
- LangChain and LangGraph for the agent framework foundation

## 📞 Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the operation logs in `cli_operations.log`
3. Consult the detailed documentation in `README_CLI_DEMO.md`
4. Review demo results in `CLI_DEMO_RESULTS.md`

---

Built with ❤️ using Python, OpenAI API, and Google Ads API

**Note**: This is a demonstration tool showcasing AI-powered CLI interactions with Google Ads. All operations are logged with rollback instructions for safe testing and development.
