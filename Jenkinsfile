pipeline {
    agent any

    environment {
        DOCKERHUB_USER = 'ouassimmendil'
        IMAGE_TAG      = "${env.BUILD_NUMBER}-${env.GIT_COMMIT.take(7)}"
    }

    triggers { pollSCM('H/2 * * * *') }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Build') {
            steps {
                sh 'echo "Dependencies are installed inside Docker (see Test stage)"'
            }
        }

        stage('Test') {
            steps {
                sh '''
                  docker build -t test-booking -f - ./booking_service <<'EOF'
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "manage.py", "test", "--settings=booking_project.settings_test"]
EOF
                  docker run --rm test-booking

                  docker build -t test-validation -f - ./validation_service <<'EOF'
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "manage.py", "test", "--settings=validation_project.settings_test"]
EOF
                  docker run --rm test-validation
                '''
            }
        }

        stage('Build Docker Images') {
            steps {
                sh '''
                  docker build -t $DOCKERHUB_USER/transit-booking:$IMAGE_TAG ./booking_service
                  docker build -t $DOCKERHUB_USER/transit-validation:$IMAGE_TAG ./validation_service
                '''
            }
        }

        stage('Tag Images') {
            steps {
                sh '''
                  docker tag $DOCKERHUB_USER/transit-booking:$IMAGE_TAG $DOCKERHUB_USER/transit-booking:latest
                  docker tag $DOCKERHUB_USER/transit-validation:$IMAGE_TAG $DOCKERHUB_USER/transit-validation:latest
                '''
            }
        }

        stage('Push Images') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                 usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh '''
                      echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
                      docker push $DOCKERHUB_USER/transit-booking:$IMAGE_TAG
                      docker push $DOCKERHUB_USER/transit-validation:$IMAGE_TAG
                      docker push $DOCKERHUB_USER/transit-booking:latest
                      docker push $DOCKERHUB_USER/transit-validation:latest
                    '''
                }
            }
        }

                stage('Deploy') {
            steps {
                withCredentials([file(credentialsId: 'kubeconfig-transit', variable: 'KUBECONFIG')]) {
                    sh '''
                      kubectl set image deployment/booking booking=$DOCKERHUB_USER/transit-booking:$IMAGE_TAG -n transit
                      kubectl set image deployment/validation validation=$DOCKERHUB_USER/transit-validation:$IMAGE_TAG -n transit
                      kubectl rollout status deployment/booking -n transit --timeout=180s
                      kubectl rollout status deployment/validation -n transit --timeout=180s
                      kubectl get pods -n transit
                    '''
                }
            }
        }
    }

    post {
        always { sh 'docker logout || true' }
    }
}