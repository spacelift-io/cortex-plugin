# Spacelift Cortex Plugin Terraform Configuration

> [!WARNING]
> This repository has been archived and is no longer maintained.

This Terraform configuration deploys the Spacelift plugin to Cortex using the REST API provider.

## Prerequisites

- Terraform or OpenTofu installed
- Node.js and npm installed
- Cortex API token with 'Edit plugins' permission
- Spacelift API credentials (key ID and secret)
- AWS Access

This module *will* create an API gateway and lambda function in your AWS account.
This function *must* be publicly accessible.
The lambda calls the Spacelift API for the plugin. It can list stacks with their metrics and trigger runs, nothing else.

## Permissions

- Create a separate Spacelift API key for this plugin and give it only the access it needs. Everyone who can open the
  plugin sees the stacks this key can read.
- `Trigger Run` works on every stack where the key can trigger runs. Use a read-only key if you don't want runs
  triggered from Cortex.
- `minimum_role_required` sets the lowest Cortex role that can open the plugin. The default is `VIEWER`.

## Usage

First, you *must* create a Cortex proxy manually to use this plugin. Cortex does not have a public API to create
proxies, so this step cannot be automated via Terraform.

1. In cortex, navigate to `Plugins` -> `Create Proxy` at the top right of the Plugins screen.
2. Only create a basic proxy pointed to google intially. We will modify it later.

- Give it a `name`, e.g. `Spacelift Proxy`
- Give it a `path`, e.g. `spacelift` (this will be used as the `proxy_path` in the terraform module later)
- **!Important**: It must have initial URL prefixes to create the proxy. Recommend just temporarily adding
  `https://google.com` as a placeholder. We will delete it later.

3. Cick `Create Proxy` (the first red box in the screenshot below should be the only thing you've filled out)
4. Update the `proxy_path` variable in your tf code (example below) to match the path you set in step 2.
5. Apply the tf code to create the plugin.
  - ```terraform
     module "cortex_spacelift_plugin" {
       source = "github.com/spacelift-io/cortex-plugin?ref=v1.1.0"

       cortex_api_token     = "{your_cortex_api_token}"
       spacelift_endpoint   = "https://{youraccount}.app.spacelift.io"
       spacelift_key_id     = "{your_spacelift_key_id}"
       spacelift_key_secret = "{your_spacelift_key_secret}"
       proxy_path           = "{your_proxy_path}"

       aws_region            = "us-east-1"
       plugin_tag            = "spacelift"
       plugin_name           = "spacelift"
       plugin_description    = "Spacelift plugin for Cortex"
       minimum_role_required = "VIEWER"
     }

     output "proxy_configuration" {
       value = module.cortex_spacelift_plugin.proxy_configuration
     }
     ```
6. You will get an output similar to below. This is the configuration you need to use in the proxy you created in step 2.
   The output contains the URL prefix of the API Gateway endpoint created by the terraform module, with the headers that need to be added to requests to it. You can also see an example of the proxy configuration in the screenshot further down the page. The screenshot is from v1.0.0: skip the Spacelift URL prefix and the `x-spacelift-endpoint` header.
   Example output:
  - ```terraform
        {
           "https://h3kmnjudj4.execute-api.us-east-1.amazonaws.com/prod/auth" = {
             urlHeaders = [
               {
                 name  = "x-spacelift-key-id"
                 value = "{{ secrets.spacelift_key_id }}"
               },
               {
                 name  = "x-spacelift-key-secret"
                 value = "{{ secrets.spacelift_key_secret }}"
               }
             ]
           }
        }
        ```

7. Go back to the proxy in cortex (`Plugins` -> `Proxies`), and edit it. Use the above output to create a URL Prefix in the proxy config. You can also delete the initial url prefix you created in step 2.
  ![proxy.png](proxy.png)
8. Save the proxy.

**You are done! You can now use the Spacelift plugin in Cortex**

## Upgrading from v1.0.0

The proxy no longer needs the URL prefix of your Spacelift endpoint or the `x-spacelift-endpoint` header. Both can be
removed after the upgrade. Reload any Cortex tab that has the plugin open.
