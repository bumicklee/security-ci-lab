# s3.tf: 영수증 파일을 두는 S3 버킷입니다(05-03).
# V21 ① 고침: ACL을 private으로 바꾸고 공개 접근 차단을 모두 켰습니다(fixes/V21.patch).
# 접근 로그 버킷은 이 실습 범위 밖이라 예외로 두고 만료일을 달았습니다(05-03 5단계).
# Checkov에서 같은 결과를 억제할 때는 리소스 안에 checkov 억제 주석(skip, 체크 ID, 이유)을 답니다. 주석 예시를 그대로 적으면 Checkov 3.4.15가 이 줄을 억제 주석으로 읽다가 멈춥니다(P3 실측). 로깅 체크 ID는 CKV_AWS_18

#trivy:ignore:aws-s3-enable-logging:exp:2027-03-31
resource "aws_s3_bucket" "receipts" {
  bucket = var.receipts_bucket_name
}

resource "aws_s3_bucket_ownership_controls" "receipts" {
  bucket = aws_s3_bucket.receipts.id
  rule {
    object_ownership = "BucketOwnerPreferred"
  }
}

resource "aws_s3_bucket_acl" "receipts" {
  depends_on = [aws_s3_bucket_ownership_controls.receipts]
  bucket     = aws_s3_bucket.receipts.id
  acl        = "private"
}

# 공개 ACL·공개 정책을 모두 막습니다(Checkov CKV_AWS_53~56).
resource "aws_s3_bucket_public_access_block" "receipts" {
  bucket                  = aws_s3_bucket.receipts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# 저장 데이터 암호화(Checkov CKV_AWS_19)
resource "aws_s3_bucket_server_side_encryption_configuration" "receipts" {
  bucket = aws_s3_bucket.receipts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
