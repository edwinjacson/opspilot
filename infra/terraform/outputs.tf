output "service_url" {
  value = "https://${aws_apprunner_service.opspilot.service_url}"
}

output "ecr_repository_url" {
  value = aws_ecr_repository.opspilot.repository_url
}
