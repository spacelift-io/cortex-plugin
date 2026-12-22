import { SpaceStack } from '../types/spacelift';
import { CortexApi } from '@cortexapps/plugin-core';

import SPACELIFT_AUTH_LAMBDA_URL from '../components/TF_build_consts';

export class SpaceliftService {
  private async callLambda(operation: string, params?: Record<string, string>): Promise<any> {
    const response = await CortexApi.proxyFetch(SPACELIFT_AUTH_LAMBDA_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ operation, ...params }),
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}. Details: ${await response.text()}`);
    }

    return await response.json();
  }

  async getAllStacksWithMetrics(): Promise<{ endpoint: string, stacks: SpaceStack[] }> {
    return this.callLambda('stacks');
  }

  async triggerRun(stackId: string): Promise<string> {
    const { runId } = await this.callLambda('triggerRun', { stackId });
    return runId;
  }
}
