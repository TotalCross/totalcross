# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Dump all register sets for the stopped LLDB process threads."""

import lldb


target = lldb.debugger.GetSelectedTarget()
process = target.GetProcess()
for thread in process:
    thread.Select()
    print("THREAD REGISTERS id=%s index=%s" % (thread.GetThreadID(), thread.GetIndexID()))
    lldb.debugger.GetCommandInterpreter().HandleCommand("register read --all")
