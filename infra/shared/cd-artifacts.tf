data "aws_caller_identity" "cd_artifacts" {}

# Stockage prive des artefacts de livraison.
# Le bucket reste disponible pendant les suspensions.

resource "aws_s3_bucket" "cd_artifacts" {
  bucket_prefix = "signalo-cd-artifacts-"
  force_destroy = false

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name    = "signalo-cd-artifacts"
    Purpose = "Deployment pipeline artifacts"
  }
}

resource "aws_s3_bucket_versioning" "cd_artifacts" {
  bucket = aws_s3_bucket.cd_artifacts.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "cd_artifacts" {
  bucket = aws_s3_bucket.cd_artifacts.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "cd_artifacts" {
  bucket = aws_s3_bucket.cd_artifacts.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "cd_artifacts" {
  bucket = aws_s3_bucket.cd_artifacts.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_policy" "cd_artifacts" {
  bucket = aws_s3_bucket.cd_artifacts.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"

        Resource = [
          aws_s3_bucket.cd_artifacts.arn,
          "${aws_s3_bucket.cd_artifacts.arn}/*"
        ]

        Condition = {
          Bool = {
            "aws:SecureTransport" = "false"
          }
        }
      },
      {
        Sid       = "DenyUnauthorizedReleaseWrites"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"

        Resource = [
          "${aws_s3_bucket.cd_artifacts.arn}/releases/*"
        ]

        Condition = {
          ArnNotEquals = {
            "aws:PrincipalArn" = "arn:aws:iam::${data.aws_caller_identity.cd_artifacts.account_id}:role/signalo-release-publisher"
          }
        }
      },
      {
        Sid       = "DenyReleaseObjectDeletion"
        Effect    = "Deny"
        Principal = "*"

        Action = [
          "s3:DeleteObject",
          "s3:DeleteObjectVersion"
        ]

        Resource = [
          "${aws_s3_bucket.cd_artifacts.arn}/releases/*"
        ]
      },
      {
        Sid       = "DenyUnencryptedReleaseWrites"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"

        Resource = [
          "${aws_s3_bucket.cd_artifacts.arn}/releases/*"
        ]

        Condition = {
          StringNotEquals = {
            "s3:x-amz-server-side-encryption" = "AES256"
          }
        }
      },
      {
        Sid       = "DenyUnconditionalReleaseWrites"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"

        Resource = [
          "${aws_s3_bucket.cd_artifacts.arn}/releases/*"
        ]

        Condition = {
          StringNotEquals = {
            "s3:if-none-match" = "*"
          }
        }
      }
    ]
  })

  depends_on = [
    aws_s3_bucket_public_access_block.cd_artifacts
  ]
}

resource "aws_s3_bucket_lifecycle_configuration" "cd_artifacts" {
  bucket = aws_s3_bucket.cd_artifacts.id

  rule {
    id     = "expire-pipeline-artifacts"
    status = "Enabled"

    filter {
      prefix = "pipeline/"
    }

    expiration {
      days = 30
    }

    noncurrent_version_expiration {
      noncurrent_days = 7
    }
  }

  rule {
    id     = "expire-deployment-evidence"
    status = "Enabled"

    filter {
      prefix = "evidence/"
    }

    expiration {
      days = 90
    }

    noncurrent_version_expiration {
      noncurrent_days = 7
    }
  }

  rule {
    id     = "abort-incomplete-uploads"
    status = "Enabled"

    filter {}

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }

  depends_on = [
    aws_s3_bucket_versioning.cd_artifacts
  ]
}

output "cd_artifacts_bucket_name" {
  description = "Bucket prive des artefacts de livraison"
  value       = aws_s3_bucket.cd_artifacts.id
}

output "cd_artifacts_bucket_arn" {
  description = "ARN du bucket des artefacts de livraison"
  value       = aws_s3_bucket.cd_artifacts.arn
}
