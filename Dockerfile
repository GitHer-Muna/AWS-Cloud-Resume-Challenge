# Dockerfile for AWS Cloud Resume Challenge Backend
# This allows you to test the Lambda function locally

FROM public.ecr.aws/lambda/python:3.11

# Copy requirements file
COPY backend/requirements.txt ${LAMBDA_TASK_ROOT}/

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy function code
COPY backend/app.py ${LAMBDA_TASK_ROOT}/

# Set the CMD to your handler
CMD [ "app.lambda_handler" ]
