resource "aws_s3_bucket" "photos_test" {
  count = var.environment == "test" ? 1 : 0

  bucket_prefix = "signalo-test-photos-"
  force_destroy = false

  tags = {
    Name = "signalo-test-photos"
  }
}

resource "aws_s3_bucket" "photos_prod" {
  count = var.environment == "prod" ? 1 : 0

  bucket_prefix = "signalo-prod-photos-"
  force_destroy = false

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name = "signalo-prod-photos"
  }
}

locals {
  photos_bucket_id = one(concat(
    aws_s3_bucket.photos_test[*].id,
    aws_s3_bucket.photos_prod[*].id
  ))

  photos_bucket_arn = one(concat(
    aws_s3_bucket.photos_test[*].arn,
    aws_s3_bucket.photos_prod[*].arn
  ))
}

resource "aws_s3_bucket_ownership_controls" "photos" {
  bucket = local.photos_bucket_id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_public_access_block" "photos" {
  bucket = local.photos_bucket_id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "photos" {
  bucket = local.photos_bucket_id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "photos" {
  bucket = local.photos_bucket_id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_policy" "photos" {
  bucket = local.photos_bucket_id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"

        Resource = [
          local.photos_bucket_arn,
          "${local.photos_bucket_arn}/*"
        ]

        Condition = {
          Bool = {
            "aws:SecureTransport" = "false"
          }
        }
      }
    ]
  })

  depends_on = [
    aws_s3_bucket_public_access_block.photos
  ]
}

resource "aws_s3_bucket_lifecycle_configuration" "photos" {
  bucket = local.photos_bucket_id

  depends_on = [
    aws_s3_bucket_versioning.photos
  ]

  dynamic "rule" {
    for_each = toset(["photos/", "thumbnails/"])

    content {
      id     = "retention-${trim(rule.value, "/")}"
      status = "Enabled"

      filter {
        prefix = rule.value
      }

      expiration {
        days = 1095
      }

      noncurrent_version_expiration {
        noncurrent_days = 7
      }
    }
  }

  dynamic "rule" {
    for_each = toset(["photos/", "thumbnails/"])

    content {
      id     = "delete-markers-${trim(rule.value, "/")}"
      status = "Enabled"

      filter {
        prefix = rule.value
      }

      expiration {
        expired_object_delete_marker = true
      }
    }
  }
}
