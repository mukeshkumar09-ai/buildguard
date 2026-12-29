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
        BUILD_ROCKY = 'docker build --progress=plain -f docker/Dockerfile.rocky'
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

        // One after the other, not in parallel, so the logs do not get mixed
        // and the analyzer can tell which stage failed.
        stage('Compile on Rocky') {
            steps {
                sh '$BUILD_ROCKY --target build .'
            }
        }

        stage('Test on Rocky') {
            steps {
                sh '$BUILD_ROCKY --target test .'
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
