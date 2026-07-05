FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY bot.py config.py gemini_client.py moderation.py prompts.py ./

# Run the bot
CMD ["python", "bot.py"]
