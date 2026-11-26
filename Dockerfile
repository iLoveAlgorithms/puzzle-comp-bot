# Use current python version as base
FROM python:3.12

WORKDIR /app

# Copy dependencies for bot
COPY requirements.txt /app/

# Install dependencies for bot
RUN pip install -r requirements.txt

# Copy rest of app 
COPY . /app

#

# Run the bot
CMD python main.py