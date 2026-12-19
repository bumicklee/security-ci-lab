# s3.tf: 영수증 파일을 두는 S3 버킷입니다(05-03).
# V21 ①: 버킷 ACL이 public-read라 누구나 읽을 수 있습니다(fixes/V21.patch에서 고침).
# Checkov CKV_AWS_20, trivy config의 S3 공개 접근 검사가 잡을 것으로 예상합니다.

resource "aws_s3_bucket" "receipts" {
  bucket = var.receipts_bucket_name
}

resource "aws_s3_bucket_ownership_controls" "receipts" {
  bucket = aws_s3_bucket.receipts.id
  rule {
    object_ownership = "BucketOwnerPreferred"
  }
}

# V21 ①: 공개 읽기 ACL
resource "aws_s3_bucket_acl" "receipts" {
  depends_on = [aws_s3_bucket_ownership_controls.receipts]
  bucket     = aws_s3_bucket.receipts.id
  acl        = "public-read"
}
