export type LoginReq = { identifier: string; password: string };
export type LoginRes = { user: { id: string; name: string; email: string }; mfa_enabled?: boolean };
export type RegisterReq = { fullname: string; username: string; email: string; password: string };
export type RegisterRes = { ok: true };
