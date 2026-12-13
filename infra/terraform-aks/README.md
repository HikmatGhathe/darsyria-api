# DarSyria – Azure AKS infrastructure (Terraform)

Status: prepared infrastructure configuration, not deployed to Azure. This root is separate from the original Azure VM configuration in infra/terraform. Do not apply either root as part of interview preparation.

## Architecture

Terraform provisions a dedicated resource group, Basic ACR, a managed AKS cluster with an initial single worker node, a GitHub user-assigned managed identity, a federated OIDC credential and scoped role assignments. AKS provisions its node resource group and default networking. GitHub Actions builds and pushes the backend image; Kubernetes deploys it via k8s/deployment.yaml and k8s/service.yaml.

- GitHub identity: AcrPush on ACR, AKS Cluster User Role, AKS RBAC Writer scoped to the default namespace.
- AKS kubelet identity: AcrPull on ACR (different identity).
- The registry uses registry-wide RBAC, not ABAC mode. Admin registry credentials are disabled.
- The cluster uses Entra ID and Azure RBAC, with local accounts disabled.
- Public Azure endpoints are intentionally used for GitHub-hosted runners; production should evaluate private endpoints and private runners.
- One worker node is not highly available. The AKS Free control-plane tier does NOT make the worker VM, disk, registry or networking free.

## Files

- versions.tf: Terraform and AzureRM provider requirements
- variables.tf: subscription, region, resource names, node sizing, trusted repository and branch
- main.tf: resource group, ACR, AKS and AcrPull role
- identity.tf: GitHub managed identity, federated credential and CI permissions
- outputs.tf: resource names and Azure IDs for the application workflow

## Safe offline checks

From this directory:

```bash
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

These checks do not provision resources. Initialization requires provider downloads. Validation does not verify Azure quotas, resource availability or actual deployment. A future Terraform plan requires an authenticated Azure account and the correct subscription.

## Future provisioning (not performed)

Use an authorized Azure subscription, check regional VM availability, pricing, quotas, resource provider registrations and role-assignment permissions. Configure a separate secured remote state backend with locking before team use. Never commit state or actual tfvars/plan files. Supply subscription_id through TF_VAR_subscription_id or a local ignored tfvars file.

```bash
terraform init
terraform plan -out=aks.tfplan
```

Review the plan and all costs before any authorized apply. The new resource group has prevent_destroy enabled as a safety guard; deliberate cleanup requires reviewing and removing that guard first. Do not reuse the old resource group; if the proposed resource group already exists, choose another name or explicitly import appropriate resources. ACR names are globally unique; adjust acr_name if necessary.

After provisioning, set the three GitHub Actions secrets from the corresponding outputs: AZURE_CLIENT_ID, AZURE_TENANT_ID and AZURE_SUBSCRIPTION_ID. Keep ACR_NAME, RESOURCE_GROUP and AKS_NAME in deploy-azure-aks.yml aligned with the outputs. The registry hostname in k8s/deployment.yaml is a placeholder overridden by the pipeline; update it for direct manual deployment. The OIDC credential trusts only the configured branch. If moving to main, update the trust deliberately. GitHub workflow_dispatch requires the workflow to exist on the default branch before it can be manually dispatched. Do not merge this interview branch simply to trigger a run.

The backend still needs PostgreSQL with pgvector, a Kubernetes Secret named darsyria-secrets (including DATABASE_URL and application settings), and frontend/external routing if publishing the full site. Create them separately using secure configuration. The backend performs migrations at startup; production should run migrations as a controlled job and test rollback. Add monitoring, stronger tests, separate namespaces and production networking as needed.

This configuration has not been applied or tested end to end.
