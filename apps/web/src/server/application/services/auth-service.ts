export interface Credentials {
  username: string;
  password: string;
}

export interface Registration extends Credentials {
  email: string;
}

export interface Tokens {
  access: string;
  refresh?: string;
}

export interface Account {
  username: string;
  nome?: string | null;
}

export class AuthApiError extends Error {
  constructor(
    readonly status: number,
    readonly fields: Record<string, string[]> = {},
  ) {
    super("A operação de conta falhou.");
  }
}

export interface AuthGateway {
  login(input: Credentials): Promise<Required<Tokens>>;
  register(input: Registration): Promise<void>;
  recover(email: string): Promise<void>;
  refresh(token: string): Promise<Tokens>;
  account(token: string): Promise<Account>;
}

export async function renewAccountSession(gateway: AuthGateway, refresh: string): Promise<Tokens> {
  const tokens = await gateway.refresh(refresh);
  await gateway.account(tokens.access);
  return tokens;
}
