# AWS CI/CD Setup Guide — GymGenAI

## Architecture
GitHub Push → GitHub Actions → ECR (Docker image) → ECS Fargate (running container)
Secrets stored in AWS Secrets Manager. DB on RDS PostgreSQL.

---

## Step 1 — AWS Resources to Create (one-time)

### 1.1 ECR Repository
```bash
aws ecr create-repository --repository-name gymgenai-backend --region us-east-1
```

### 1.2 ECS Cluster
```bash
aws ecs create-cluster --cluster-name gymgenai-cluster
```

### 1.3 CloudWatch Log Group
```bash
aws logs create-log-group --log-group-name /ecs/gymgenai
```

### 1.4 RDS PostgreSQL (production DB)
- Engine: PostgreSQL 16
- Instance: db.t3.micro (free tier)
- DB name: gymgenai
- Store the connection string in Secrets Manager (next step)

### 1.5 Secrets Manager — store all secrets
```bash
aws secretsmanager create-secret --name gymgenai/DATABASE_URL \
  --secret-string "postgresql+asyncpg://user:pass@<RDS_HOST>:5432/gymgenai"

aws secretsmanager create-secret --name gymgenai/JWT_SECRET \
  --secret-string "your-strong-jwt-secret-min-32-chars"

aws secretsmanager create-secret --name gymgenai/AZURE_OPENAI_ENDPOINT \
  --secret-string "https://your-resource.openai.azure.com/"

aws secretsmanager create-secret --name gymgenai/AZURE_OPENAI_API_KEY \
  --secret-string "your-api-key"

aws secretsmanager create-secret --name gymgenai/AZURE_OPENAI_DEPLOYMENT \
  --secret-string "your-deployment-name"
```

### 1.6 IAM Role for ECS
Create role `ecsTaskExecutionRole` with these managed policies:
- `AmazonECSTaskExecutionRolePolicy`
- `SecretsManagerReadWrite` (or a scoped policy for gymgenai/* secrets)

### 1.7 Register Task Definition
```bash
# Replace <ACCOUNT_ID> and <REGION> in infra/aws/task-definition.json first
aws ecs register-task-definition --cli-input-json file://infra/aws/task-definition.json
```

### 1.8 Create ECS Service
```bash
aws ecs create-service \
  --cluster gymgenai-cluster \
  --service-name gymgenai-service \
  --task-definition gymgenai-task \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<SUBNET_ID>],securityGroups=[<SG_ID>],assignPublicIp=ENABLED}"
```

---

## Step 2 — GitHub Secrets to Add

Go to GitHub repo → Settings → Secrets and variables → Actions → New secret:

| Secret Name             | Value                          |
|-------------------------|--------------------------------|
| `AWS_ACCESS_KEY_ID`     | IAM user access key            |
| `AWS_SECRET_ACCESS_KEY` | IAM user secret key            |

> Create a dedicated IAM user with these permissions:
> `AmazonECR_FullAccess`, `AmazonECS_FullAccess`

---

## Step 3 — Update task-definition.json

Replace placeholders in `infra/aws/task-definition.json`:
- `<ACCOUNT_ID>` → your 12-digit AWS account ID
- `<REGION>` → e.g. `us-east-1`
- `<ECR_REGISTRY>` → `<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com`

---

## Step 4 — Push to main

```bash
git add .
git commit -m "add CI/CD"
git push origin main
```

Pipeline runs automatically:
1. ✅ Tests pass
2. 🐳 Docker image built & pushed to ECR
3. 🚀 ECS service updated with new image

---

## CI/CD Flow

```
git push main
    │
    ▼
GitHub Actions
    ├── pytest (tests must pass)
    │
    ├── docker build + push → ECR
    │
    └── ECS update task definition → rolling deploy → Fargate
```

---

## Estimated AWS Cost (minimal setup)
| Service         | Cost          |
|-----------------|---------------|
| ECS Fargate     | ~$10-15/month (0.25 vCPU, 0.5GB) |
| RDS t3.micro    | ~$15/month    |
| ECR             | ~$0.10/GB     |
| Secrets Manager | ~$0.40/secret/month |
| **Total**       | **~$30-35/month** |
