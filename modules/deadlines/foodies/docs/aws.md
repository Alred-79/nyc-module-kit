# Foodies AWS deployment

The stack runs one FastAPI service and job worker on ECS Fargate in Ohio. The container uses a task role for DynamoDB, Bedrock, and optional S3/Textract access. Cognito access tokens identify each operator. CloudFront provides an AWS-managed HTTPS address for the desktop site. The custom-domain API deployment terminates HTTPS on a regional Application Load Balancer. Creating the stack starts billed resources.

The existing desktop pilot deploys with `scripts/deploy_foodies.py`. The automated path scopes ECR credentials to a temporary Docker config for each image push. [Desktop pitch and deployment commands](phone.md)

## Check the container locally

Build the deployment architecture and start the credential-free fixture service on a loopback port.

```sh
docker build --platform linux/amd64 -t foodies:local .
docker run --rm --platform linux/amd64 -p 127.0.0.1:8010:8000 foodies:local
```

Open `http://127.0.0.1:8010/docs`, call `POST /v1/demo-session` and enter its access token under **Authorize** to exercise the API. The container uses SQLite in the service user's home directory. Mount a named volume at `/home/scout/.data` to keep fixture reports between disposable containers.

## Prepare the account

Use AWS CLI v2, a Docker builder for Linux AMD64, and a configured deployment profile. Run the account check from the repository root.

```sh
export AWS_PROFILE=blueprint
export AWS_REGION=us-east-2
aws sts get-caller-identity
```

For a custom-domain API, choose an existing VPC with two public subnets in different availability zones, internet gateway routes, a private ECR repository, an issued Ohio ACM certificate, and a DNS hostname covered by that certificate. The task receives a public IP for outbound provider access. Its security group accepts port 8000 only from the load balancer.

Choose a tool-capable Bedrock Converse model or inference profile available to your Ohio account. Verify its access requirements, quotas and model terms. Supply its exact permitted invocation ARNs. For cross-region inference, include the inference-profile ARN and the foundation-model ARN in each destination region. The [Bedrock verification guide](bedrock.md) includes a production graph probe for the pilot model. [Bedrock model access](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html) · [Inference profile permissions](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-prereq.html)

Set these shell variables to the deployment values. The manual custom-domain example uses a regional ECR repository called `foodies`. For the existing desktop pilot, the deployment command resolves its existing repository from the network stack.

```sh
export SCOUT_STACK=foodies
export SCOUT_REPOSITORY=foodies
export SCOUT_VPC=vpc-REPLACE
export SCOUT_SUBNETS=subnet-REPLACE_A,subnet-REPLACE_B
export SCOUT_CERT_ARN='arn:aws:acm:us-east-2:ACCOUNT:certificate/CERTIFICATE_ID'
export SCOUT_MODEL_ID='REPLACE_WITH_APPROVED_MODEL_OR_PROFILE'
export SCOUT_MODEL_ARNS='REPLACE_WITH_COMMA_SEPARATED_INVOCATION_ARNS'
export SCOUT_WEATHER_CONTACT='Foodies/1.0 (REPLACE_WITH_MONITORED_CONTACT)'
export SCOUT_API_HOST='api.example.com'
```

For the desktop site, create the dedicated network stack before building the image. It supplies the public task subnets, private ALB subnets, and private ECR repository. The VPC has an internet gateway. Both private subnets use local VPC routing.

```sh
export SCOUT_STACK=blueprint-scout-pilot
export SCOUT_NETWORK="$SCOUT_STACK-network"
aws cloudformation deploy --stack-name "$SCOUT_NETWORK" --template-file infra/phone-network.yml --tags Application=CurbsideScoutPhone
network_output() {
  aws cloudformation describe-stacks --stack-name "$SCOUT_NETWORK" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue | [0]" --output text
}
SCOUT_REPOSITORY=$(network_output RepositoryName)
SCOUT_VPC=$(network_output Vpc)
SCOUT_SUBNETS=$(network_output PublicSubnets)
SCOUT_PRIVATE_SUBNETS=$(network_output PrivateSubnets)
SCOUT_CF_PREFIX=$(aws ec2 describe-managed-prefix-lists --filters Name=prefix-list-name,Values=com.amazonaws.global.cloudfront.origin-facing --query 'PrefixLists[0].PrefixListId' --output text)
```

## Build and deploy

For the desktop deployment, use `scripts/deploy_foodies.py` to build and push a fresh image with a temporary registry config and deploy its digest. For a manual stack update using an image already in ECR, set `SCOUT_TAG` to its published tag and resolve the immutable image digest.

```sh
SCOUT_REGISTRY_URI=$(aws ecr describe-repositories --repository-names "$SCOUT_REPOSITORY" --query 'repositories[0].repositoryUri' --output text)
SCOUT_REPO_ARN=$(aws ecr describe-repositories --repository-names "$SCOUT_REPOSITORY" --query 'repositories[0].repositoryArn' --output text)
SCOUT_TAG=REPLACE_WITH_PUBLISHED_ECR_IMAGE_TAG
SCOUT_DIGEST=$(aws ecr describe-images --repository-name "$SCOUT_REPOSITORY" --image-ids "imageTag=$SCOUT_TAG" --query 'imageDetails[0].imageDigest' --output text)
```

Deploy the following configuration for the **custom-domain API**.

```sh
aws cloudformation deploy --stack-name "$SCOUT_STACK" --template-file infra/scout.yml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides "Vpc=$SCOUT_VPC" "PublicSubnets=$SCOUT_SUBNETS" \
  "CertificateArn=$SCOUT_CERT_ARN" "Image=$SCOUT_REGISTRY_URI@$SCOUT_DIGEST" \
  "RepositoryArn=$SCOUT_REPO_ARN" "BedrockModelId=$SCOUT_MODEL_ID" \
  "BedrockResources=$SCOUT_MODEL_ARNS" "WeatherUserAgent=$SCOUT_WEATHER_CONTACT"
aws cloudformation describe-stacks --stack-name "$SCOUT_STACK" --query 'Stacks[0].Outputs' --output table
```

For the **desktop site**, use the same image and model parameters with CloudFront access.

```sh
aws cloudformation deploy --stack-name "$SCOUT_STACK" --template-file infra/scout.yml \
  --capabilities CAPABILITY_IAM --tags Application=CurbsideScoutPhone --parameter-overrides AccessMode=cloudfront \
  "Vpc=$SCOUT_VPC" "PublicSubnets=$SCOUT_SUBNETS" "PrivateSubnets=$SCOUT_PRIVATE_SUBNETS" \
  "CloudFrontPrefixListId=$SCOUT_CF_PREFIX" "Image=$SCOUT_REGISTRY_URI@$SCOUT_DIGEST" \
  "RepositoryArn=$SCOUT_REPO_ARN" "BedrockModelId=$SCOUT_MODEL_ID" \
  "BedrockResources=$SCOUT_MODEL_ARNS" "WeatherUserAgent=$SCOUT_WEATHER_CONTACT"
```

CloudFront terminates viewer TLS using its default certificate. It reads static files from a private S3 bucket through signed origin access control. The bucket policy scopes reads to this distribution. It sends API traffic over a CloudFront VPC origin using HTTP on the private AWS-network hop to the internal ALB. Port 80 on the ALB accepts only the CloudFront origin-facing prefix list. The API behavior forwards bearer and idempotency headers and disables shared caching. CORS for inspection uploads includes the generated HTTPS origin. [CloudFront VPC origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.html) · [Signed S3 origin access](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)

After the desktop stack finishes, [publish the Expo client](phone.md). The release tool uses the `PhoneUrl`, `WebBucket`, `DistributionId`, and `ClientId` outputs.

Use the optional parameters that apply to the pilot.

| Parameter | Purpose |
| --- | --- |
| `BrowserOrigin` | Exact HTTPS origin serving the Expo web client. Enables the API and S3 upload CORS rules for that origin. |
| `SocrataSecretArn` | Secrets Manager ARN containing a plain Socrata app token. ECS loads the value into the backend container. Use a secret encrypted with the default Secrets Manager key, or add a scoped KMS decrypt grant for your customer-managed key. |
| `EnableOCR=1` | Enables the private JPEG/PNG upload flow and Textract. Default is disabled. Manual entry works in both configurations. |
| `MapKeyExpiry` | ISO-8601 UTC expiry for a regional Amazon Location v2 render key. Supply the scoped key to the native client below. |
| `AlarmTopicArn` | Regional SNS topic for CloudWatch alarm notifications. Without a topic, alarm state remains visible in CloudWatch. |

## Connect and verify

For the custom-domain deployment, point your API hostname to the `LoadBalancerDNS` stack output using a DNS alias or CNAME as appropriate. Check the endpoint once DNS has propagated.

```sh
curl --fail "https://$SCOUT_API_HOST/health"
```

Expect `{"status":"ok","mode":"live"}`. In the Cognito console for `PoolId`, create a pilot operator with an email and temporary password. The app supports the first-login password change. Set the live client environment before starting Expo or building the release.

```dotenv
EXPO_PUBLIC_API_URL=https://api.example.com
EXPO_PUBLIC_AWS_REGION=us-east-2
EXPO_PUBLIC_COGNITO_CLIENT_ID=REPLACE_WITH_ClientId_OUTPUT
```

For native map tiles, add `EXPO_PUBLIC_LOCATION_MAP_KEY` with the render-only key from the Amazon Location console under `MapKeyName`. Set an expiration that fits the pilot, monitor usage, and rotate the public render key with client updates. All AWS credentials, model access, and provider tokens belong on the server. [Amazon Location key restrictions](https://docs.aws.amazon.com/location/latest/developerguide/using-apikeys.html)

Sign in, compare a shift, open each area's evidence dates, save a report and reopen it. Confirm a second pilot account sees only its own saved reports. Run a confirmed 5D finding, answer its questions, and mark a checklist item complete. With OCR enabled, test using a consented synthetic image. Confirm the extracted fields in the client and verify raw object deletion in the uploads bucket. The service uses a three-minute upload grant, deletes the image after processing, and configures a one-day S3 lifecycle rule for abandoned uploads. S3 schedules lifecycle deletion asynchronously. [S3 lifecycle expiration](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-expire-general-considerations.html)

## Evidence archive and operations

The image contains dated, hash-pinned public guidance PDFs. The following operator command archives a reviewed release under its own prefix in the versioned snapshots bucket.

```sh
SCOUT_SNAPSHOTS=$(aws cloudformation describe-stacks --stack-name "$SCOUT_STACK" --query "Stacks[0].Outputs[?OutputKey=='SnapshotsBucket'].OutputValue | [0]" --output text)
aws s3 cp backend/fixtures/official/ "s3://$SCOUT_SNAPSHOTS/nyc-health/$SCOUT_TAG/" \
  --recursive --exclude '*' --include '*.pdf' --checksum-algorithm SHA256
```

The deployment operator needs S3 write permission on this prefix. The task uses the reviewed documents packaged with the release. Review updated official documents and source sections, update the hashes in the domain rules, rerun offline tests and deploy a new digest to change the running corpus.

CloudWatch retains application logs for 14 days. The worker alarm counts job failures, explanation failures, and queue/lease errors. The API alarm triggers on three target HTTP 5xx responses in five minutes. Inspect the `ApiLogs`, `EcsCluster`, and `EcsService` outputs when diagnosing a failure. Read report gaps for external provider timeouts and missing coverage. A healthy HTTP endpoint verifies transport and service startup. Bedrock entitlement, third-party data freshness, map rendering, and Textract each require their own live smoke check.

The DynamoDB records, Cognito users, evidence bucket, upload bucket and web asset bucket have retain policies. Deleting the stack removes its compute and load balancer. Review retained data, ECR images, snapshots and log storage separately when ending the pilot.
