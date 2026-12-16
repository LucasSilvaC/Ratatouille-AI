"use client";

import { useActionState, useState } from "react";

import type {
  AuthFormAction,
  AuthFormState,
  AuthMode,
} from "@/server/presentation/auth/account-action-state";
import {
  loginAction,
  recoverAction,
  registerAction,
} from "@/server/presentation/auth/account.action";

const actions: Record<AuthMode, AuthFormAction> = {
  login: loginAction,
  register: registerAction,
  recover: recoverAction,
};
const initialState: AuthFormState = { status: "idle" };

export function useAuthForm(mode: AuthMode) {
  const [state, submit, pending] = useActionState(actions[mode], initialState);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  return {
    state,
    submit,
    pending,
    username,
    setUsername,
    email,
    setEmail,
    showPassword,
    togglePassword: () => setShowPassword(!showPassword),
  };
}
