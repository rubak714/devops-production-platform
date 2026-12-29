variable "project_id" {
  description = "Explicit GCP project for a separately authorised cloud lab"
  type        = string
  nullable    = false

  validation {
    condition     = length(trimspace(var.project_id)) > 0
    error_message = "Set a non-empty project ID."
  }
}

variable "region" {
  default = "europe-west3"
}

variable "cluster_name" {
  default = "devops-gke-cluster"
}