// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors

/** Roles an administrator can give a plugin to; the same four a process can be limited to. */
export const PLUGIN_ROLES = ['staff', 'manager', 'director', 'technical_admin']

/** "Mọi người" or "Vai trò Trưởng phòng, Giám đốc · Phòng Hành chính": who uses a plugin, on its card. */
export function accessSummary(
  access: { roles: string[]; departments: string[] } | undefined,
  roleLabel: (role: string) => string,
  departmentNames: Record<string, string>,
): string {
  const roles = access?.roles ?? []
  const departments = access?.departments ?? []
  if (!roles.length && !departments.length) return 'Mọi người'
  const parts: string[] = []
  if (roles.length) parts.push(`Vai trò ${roles.map(roleLabel).join(', ')}`)
  if (departments.length)
    parts.push(
      departments
        .map((id) => departmentNames[id] ?? 'Phòng ban đã xoá')
        .join(', '),
    )
  return parts.join(' · ')
}
