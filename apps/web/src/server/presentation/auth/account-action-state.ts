export type AuthMode = "login" | "register" | "recover";
export type AuthField = "username" | "email" | "password";

export type AuthFormState =
  | { status: "idle" }
  | { status: "sent" }
  | { status: "error"; message: string; fields?: Partial<Record<AuthField, string>> };

export type AuthFormAction = (
  previous: AuthFormState,
  formData: FormData,
) => Promise<AuthFormState>;
