import "server-only";

import { renewAccountSession } from "@/server/application/services/auth-service";
import { djangoAuthGateway } from "@/server/infrastructure/auth/django-auth-gateway";

export const authService = {
  login: djangoAuthGateway.login,
  register: djangoAuthGateway.register,
  recover: djangoAuthGateway.recover,
  account: djangoAuthGateway.account,
  renew: (refresh: string) => renewAccountSession(djangoAuthGateway, refresh),
};
