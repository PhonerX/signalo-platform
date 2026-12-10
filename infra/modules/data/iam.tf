# Permissions S3 du composant web — D-10
resource "aws_iam_policy" "photos_web" {
  name        = "signalo-${var.environment}-photos-web"
  description = "Permissions S3 du composant web Signalo"

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid      = "CheckPhotosBucket"
        Effect   = "Allow"
        Action   = "s3:ListBucket"
        Resource = local.photos_bucket_arn
      },
      {
        Sid    = "ReadPhotosAndThumbnails"
        Effect = "Allow"
        Action = "s3:GetObject"
        Resource = [
          "${local.photos_bucket_arn}/photos/*",
          "${local.photos_bucket_arn}/thumbnails/*"
        ]
      },
      {
        Sid      = "UploadPhotos"
        Effect   = "Allow"
        Action   = "s3:PutObject"
        Resource = "${local.photos_bucket_arn}/photos/*"
      }
    ]
  })
}

# Permissions S3 du composant worker — D-10
resource "aws_iam_policy" "photos_worker" {
  name        = "signalo-${var.environment}-photos-worker"
  description = "Permissions S3 du worker Signalo"

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid      = "ReadPhotos"
        Effect   = "Allow"
        Action   = "s3:GetObject"
        Resource = "${local.photos_bucket_arn}/photos/*"
      },
      {
        Sid      = "WriteThumbnails"
        Effect   = "Allow"
        Action   = "s3:PutObject"
        Resource = "${local.photos_bucket_arn}/thumbnails/*"
      }
    ]
  })
}
