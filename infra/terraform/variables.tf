variable "region" {
  description = "AWS region. Bedrock model availability varies by region."
  type        = string
  default     = "eu-west-2"
}

variable "image_tag" {
  description = "Image tag to deploy, set by the pipeline to the build id."
  type        = string
}

variable "bedrock_model_id" {
  description = "Bedrock chat model. Enable access to it in the Bedrock console first."
  type        = string
  default     = "anthropic.claude-3-5-haiku-20241022-v1:0"
}

variable "bedrock_embed_model_id" {
  description = "Bedrock embedding model."
  type        = string
  default     = "amazon.titan-embed-text-v2:0"
}
