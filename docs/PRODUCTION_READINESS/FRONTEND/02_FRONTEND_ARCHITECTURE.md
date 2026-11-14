# ==============================================================================
# Venruk Frontend Architecture
# Engineering Experience Platform
# ==============================================================================

Version:
1.0

Status:
Architecture Frozen

Owner:
Frontend Architecture

Classification:
Frontend Architecture

Consumes

• VPAS

• Product Strategy

• Engineering Experience Platform

Purpose

Define the complete frontend architecture for Venruk.

This document describes

• Information Architecture

• Application Architecture

• Navigation

• State Management

• Rendering

• Workspace Model

• Component Hierarchy

• API Integration

• Event Flow

• Authentication

• Frontend Package Structure

==============================================================================

# Vision

The frontend SHALL behave as an Engineering Operating System.

NOT

a dashboard.

NOT

a reporting portal.

NOT

an admin panel.

Every user interaction begins inside an Engineering Workspace.

==============================================================================

# Frontend Layers

Presentation Layer

↓

Workspace Layer

↓

Feature Layer

↓

Shared Components

↓

State Layer

↓

API Layer

↓

Backend Gateway

==============================================================================

# Information Architecture

Venruk SHALL organize around Workspaces.

Home

Engineering

Execution

Knowledge

Organization

Settings

Everything belongs to one workspace.

==============================================================================

# Workspace Architecture

Workspace

↓

Pages

↓

Sections

↓

Widgets

↓

Components

↓

Design System

Widgets SHALL never directly call backend services.

==============================================================================

# Navigation Architecture

Global Navigation

↓

Workspace Navigation

↓

Context Navigation

↓

Command Palette

↓

Deep Links

Navigation SHALL remain consistent across every workspace.

==============================================================================

# Layout Architecture

Global Layout

↓

Workspace Layout

↓

Page Layout

↓

Content Layout

↓

Widget Grid

↓

Component

==============================================================================

# Routing

/

↓

/engineering

↓

/execution

↓

/knowledge

↓

/organization

↓

/settings

Every route SHALL map to one workspace.

==============================================================================

# State Management

Server State

TanStack Query

Client State

Zustand

Local State

React

Transient State

Context

==============================================================================

# API Architecture

Frontend

↓

Gateway API

↓

VPAS Services

The frontend SHALL NEVER call internal platform modules directly.

==============================================================================

# Event Flow

User Action

↓

UI Event

↓

Command

↓

API Request

↓

Platform

↓

Response

↓

State Update

↓

UI Refresh

==============================================================================

# Authentication Flow

Login

↓

OIDC / SSO

↓

JWT

↓

Gateway

↓

Workspace

↓

Organization Context

==============================================================================

# Workspace Lifecycle

Open Workspace

↓

Load Context

↓

Load Widgets

↓

Load Data

↓

Render

↓

Realtime Updates

==============================================================================

# Widget Architecture

Widgets SHALL be

Reusable

Independent

Composable

Lazy Loaded

Permission Aware

Examples

Engineering Health

Security

Blueprint

Timeline

Execution Queue

Learning Feed

==============================================================================

# Component Hierarchy

App

↓

Workspace

↓

Page

↓

Section

↓

Widget

↓

Card

↓

Control

↓

Primitive

==============================================================================

# Search Architecture

Global Search

↓

Repositories

↓

Sessions

↓

Blueprints

↓

Reports

↓

Commands

↓

People

==============================================================================

# Realtime Architecture

Notifications

↓

WebSocket

↓

Query Refresh

↓

Widget Update

↓

Animation

==============================================================================

# Package Structure

frontend/

app/

workspaces/

widgets/

components/

layouts/

hooks/

services/

stores/

providers/

design-system/

types/

utils/

==============================================================================

# Performance Architecture

Lazy Loading

Route Splitting

Widget Virtualization

Image Optimization

Streaming

Caching

Background Refresh

==============================================================================

# Security

CSP

XSS Protection

CSRF

Secure Cookies

Permission Guards

Role-aware Rendering

==============================================================================

# Accessibility

WCAG AA

Keyboard First

ARIA

Screen Readers

Focus Management

==============================================================================

# Architecture Principles

The frontend SHALL

Remain modular

Remain composable

Remain reusable

Remain testable

Remain independent of backend implementation

Consume Gateway APIs only

==============================================================================

END
