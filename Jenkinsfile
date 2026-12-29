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

        // Also checks the service's health, and rolls back if it is not healthy.
        stage('Deploy') {
            steps {
                sh 'bash scripts/deploy.sh "$IMAGE"'
            }
        }
    }

    post {
        success { echo 'BuildGuard: build passed and the service is running' }
        failure { echo 'BuildGuard: build failed' }
    }
}
