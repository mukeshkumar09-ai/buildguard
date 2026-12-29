pipeline {
    agent any

    options {
        timeout(time: 20, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '30'))
        skipStagesAfterUnstable()
    }

    triggers {
        // Look for new commits about every 2 minutes.
        pollSCM('H/2 * * * *')
    }

    environment {
        IMAGE = "buildguard-app:${env.BUILD_NUMBER}"
        BUILD = 'docker build --progress=plain -f docker/Dockerfile.ubuntu'
    }

    stages {
        stage('Compile') {
            steps {
                sh '$BUILD --target build .'
            }
        }

        stage('Test') {
            steps {
                sh '$BUILD --target test .'
            }
        }

        stage('Package') {
            steps {
                sh '$BUILD -t $IMAGE .'
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    docker rm -f buildguard 2>/dev/null || true
                    docker run -d --name buildguard --network buildguard \
                        -p 127.0.0.1:8081:8080 $IMAGE
                '''
            }
        }

        stage('Health check') {
            steps {
                sh '''
                    for attempt in 1 2 3 4 5; do
                        if curl -fsS http://buildguard:8080/health; then
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "Service did not become healthy"
                    docker logs buildguard
                    exit 1
                '''
            }
        }
    }

    post {
        success { echo 'BuildGuard: build passed and the service is running' }
        failure { echo 'BuildGuard: build failed' }
    }
}
