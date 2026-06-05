FROM python:3.10-slim

# Set up user permissions for Hugging Face (UID 1000)
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

WORKDIR $HOME/app

# Copy all platform files into the container
COPY --chown=user . $HOME/app

# Install python dependencies
RUN pip install --no-cache-dir --upgrade -r requirements.txt

# Expose the default Hugging Face Space port
EXPOSE 7860

# Run Streamlit and bind to port 7860 and address 0.0.0.0
CMD ["streamlit", "run", "app.py", "--server.port", "7860", "--server.address", "0.0.0.0"]
