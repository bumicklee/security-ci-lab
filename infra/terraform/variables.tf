# variables.tf: V21 실습용 변수입니다(05-03).
variable "region" {
  description = "문서용 리전"
  type        = string
  default     = "ap-northeast-2"
}

variable "receipts_bucket_name" {
  description = "영수증 파일 버킷 이름(문서용)"
  type        = string
  default     = "example-shop-receipts-111122223333"
}

variable "admin_cidr" {
  description = "SSH를 허용할 관리망 대역(문서용 주소 198.51.100.0/24)"
  type        = string
  default     = "198.51.100.0/24"
}

variable "ami_id" {
  description = "문서용 AMI ID. 실제 이미지가 아닙니다"
  type        = string
  default     = "ami-0123456789abcdef0"
}
