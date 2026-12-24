pipeline {
    agent any

    options {
        disableConcurrentBuilds()
        timeout(time: 60, unit: 'MINUTES')
    }

    triggers { pollSCM('H/2 * * * *') }

    environment {
        POSTGRES_ADMIN_PASSWORD = 'ci-synthetic-postgres'
        IDENTITY_DB_PASSWORD = 'ci-synthetic-identity'
        ASSET_DB_PASSWORD = 'ci-synthetic-asset'
        RESTORATION_DB_PASSWORD = 'ci-synthetic-restoration'
        RABBITMQ_ADMIN_PASSWORD = 'ci-synthetic-rabbit'
        RABBITMQ_ASSET_PASSWORD = 'ci-synthetic-rabbit-asset'
        RABBITMQ_RESTORATION_PASSWORD = 'ci-synthetic-rabbit-restoration'
        RABBITMQ_INFERENCE_PASSWORD = 'ci-synthetic-rabbit-inference'
        S3_ACCESS_KEY = 'ci-synthetic-s3-access'
        S3_SECRET_KEY = 'ci-synthetic-s3-secret'
        CSRF_SIGNING_SECRET = 'ci-synthetic-csrf'
        ADMIN_EMAIL = 'admin@medrestore.local'
        ADMIN_PASSWORD = 'ci-synthetic-admin'
        ADMIN_FULL_NAME = 'CI Admin'
        TRUSTED_ORIGIN = 'https://localhost:8443'
        JWT_PRIVATE_KEY_PATH = './secrets/jwt-private.pem'
        JWT_PUBLIC_KEY_PATH = './secrets/jwt-public.pem'
        GATEWAY_SERVICE_TOKEN = 'ci-synthetic-gateway-token'
        RESTORATION_SERVICE_TOKEN = 'ci-synthetic-restoration-token'
        ASSET_SERVICE_TOKEN = 'ci-synthetic-asset-token'
        INFERENCE_SERVICE_TOKEN = 'ci-synthetic-inference-token'
    }

    stages {
        stage('Toolchain') {
            steps {
                sh '''
                    set -eu
                    java -version
                    python3 --version
                    node --version
                    docker compose version
                '''
            }
        }
        stage('Submission safety') {
            steps {
                sh '''
                    set -eu
                    test -z "$(git ls-files '*.pt' '*.pth' '*.ckpt' '*.safetensors' '*.onnx' '*.h5' '*.hdf5')"
                    test -z "$(git ls-files '.env' 'ci/.env' 'secrets/*' 'compose.local.yaml')"
                '''
            }
        }
        stage('Contracts') {
            steps {
                sh '''
                    set -eu
                    python3 -m venv .ci-venv
                    .ci-venv/bin/python -m pip install --disable-pip-version-check PyYAML==6.0.3 jsonschema==4.26.0
                    .ci-venv/bin/python docs/contracts/validate_contracts.py
                    .ci-venv/bin/python docs/contracts/validate_edge_cases.py
                '''
            }
        }
        stage('Java services') {
            steps { sh './mvnw -B -ntp clean verify' }
        }
        stage('Inference service') {
            steps {
                sh '''
                    set -eu
                    .ci-venv/bin/python -m pip install --disable-pip-version-check --index-url https://download.pytorch.org/whl/cpu 'torch>=2,<3'
                    .ci-venv/bin/python -m pip install --disable-pip-version-check -r services/inference-service/inference_service/requirements.txt pytest==8.4.2
                    cd services/inference-service
                    ../../.ci-venv/bin/python -m pytest inference_service/tests -q
                '''
            }
        }
        stage('Frontend') {
            steps {
                sh '''
                    set -eu
                    for file in frontend/js/*.js frontend/js/pages/*.js; do node --check "$file"; done
                    node --test frontend/tests/*.test.mjs
                '''
            }
        }
        stage('Compose and images') {
            steps {
                sh '''
                    set -eu
                    docker compose config --quiet
                    docker compose --parallel 1 build
                    docker build -t medrestore/inference-service:0.1.0 services/inference-service
                '''
            }
        }
    }

    post {
        always { junit allowEmptyResults: true, testResults: '**/target/surefire-reports/*.xml' }
    }
}
