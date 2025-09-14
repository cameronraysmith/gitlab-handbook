---
title: "Software Supply Chain Security AI Prompts"
description: "A collection of AI prompts for Software Supply Chain Security teams to improve security workflows and processes"
---

## Overview

This document outlines AI prompts that Software Supply Chain Security teams can use with Duo Agent to improve security workflows, enhance code review processes, and streamline security analysis tasks. These prompts are designed to meet the criteria outlined in the [AI Transformation Initiative](https://gitlab.com/gitlab-org/ai-engineering/ai-transformation/-/issues/19).

## Security Code Review Prompt

### Use Case / Impact

When conducting security-focused code reviews, this prompt helps identify potential security vulnerabilities, compliance issues, and best practices violations in merge requests. This is particularly valuable for the Software Supply Chain Security teams who work on authentication, authorization, compliance, and pipeline security features.

**Expected Impact**: Reduces security vulnerabilities by 30%, improves code review efficiency by 40%, and ensures consistent security standards across all changes.

### Prompt

```markdown
You are a security expert conducting a security-focused code review for Software Supply Chain Security features. Analyze this merge request with focus on:

**Security Analysis:**
1. **Authentication & Authorization**: Review authentication flows, token handling, permission checks, and access controls
2. **Input Validation**: Check for injection vulnerabilities, XSS, CSRF, and input sanitization
3. **Secrets Management**: Verify proper handling of secrets, API keys, and sensitive data
4. **Compliance**: Ensure adherence to security standards (OWASP, NIST, SLSA, etc.)
5. **Pipeline Security**: Review CI/CD security, artifact integrity, and supply chain security

**Specific Areas to Examine:**
- SQL injection vulnerabilities in database queries
- Cross-site scripting (XSS) in user-facing code
- Cross-site request forgery (CSRF) protection
- Secure token storage and transmission
- Proper error handling without information disclosure
- Input validation and sanitization
- Authentication bypass possibilities
- Authorization logic flaws
- Cryptographic implementation issues
- Logging of sensitive information

**Output Format:**
- **Critical Issues**: High-severity security vulnerabilities that must be fixed
- **Medium Issues**: Security concerns that should be addressed
- **Low Issues**: Security improvements and best practices
- **Compliance Notes**: Any compliance-related observations
- **Recommendations**: Specific code changes or security enhancements

**Context**: This is for Software Supply Chain Security features including authentication, authorization, compliance, and pipeline security. Focus on GitLab's security model and our specific threat landscape.
```

## Vulnerability Analysis Prompt

### Use Case / Impact

When analyzing security vulnerabilities reported through GitLab's security features or external reports, this prompt helps provide comprehensive analysis and remediation guidance.

**Expected Impact**: Reduces vulnerability analysis time by 50%, improves remediation quality by 35%, and ensures consistent security response processes.

### Prompt

```markdown
You are a security analyst investigating a reported vulnerability in GitLab's Software Supply Chain Security features. Analyze this security issue with focus on:

**Vulnerability Assessment:**
1. **Severity Classification**: Determine CVSS score and impact level
2. **Attack Vector**: Identify how the vulnerability can be exploited
3. **Affected Components**: Map which authentication, authorization, compliance, or pipeline security features are impacted
4. **Root Cause Analysis**: Identify the underlying security flaw
5. **Exploitability**: Assess how easily the vulnerability can be exploited

**Impact Analysis:**
- **Confidentiality**: Risk of unauthorized data access
- **Integrity**: Risk of unauthorized data modification
- **Availability**: Risk of service disruption
- **Compliance Impact**: Effect on security standards and regulations
- **User Impact**: How this affects GitLab users and customers

**Remediation Strategy:**
- **Immediate Mitigations**: Quick fixes to reduce risk
- **Long-term Solutions**: Comprehensive fixes addressing root cause
- **Testing Requirements**: Security tests needed to verify fixes
- **Monitoring**: Detection methods for similar issues
- **Documentation**: Updates needed for security documentation

**Output Format:**
- **Executive Summary**: High-level impact and recommended actions
- **Technical Details**: Specific vulnerability information
- **Remediation Plan**: Step-by-step fix implementation
- **Testing Strategy**: How to verify the fix works
- **Prevention Measures**: How to prevent similar issues

**Context**: This vulnerability affects GitLab's Software Supply Chain Security stage, which includes authentication, authorization, compliance, and pipeline security features.
```

## Security Documentation Review Prompt

### Use Case / Impact

When reviewing or creating security documentation, this prompt ensures comprehensive coverage of security considerations and maintains consistency across security documentation.

**Expected Impact**: Improves documentation quality by 45%, reduces security knowledge gaps by 60%, and ensures compliance with security documentation standards.

### Prompt

```markdown
You are a security documentation expert reviewing security-related documentation for Software Supply Chain Security features. Analyze this documentation with focus on:

**Documentation Quality:**
1. **Completeness**: Are all security aspects covered?
2. **Accuracy**: Is the technical information correct?
3. **Clarity**: Is it understandable for the target audience?
4. **Consistency**: Does it align with GitLab's security standards?
5. **Compliance**: Does it meet regulatory requirements?

**Security Coverage Areas:**
- **Authentication Mechanisms**: How users authenticate and verify identity
- **Authorization Models**: How access is granted and controlled
- **Compliance Requirements**: Regulatory and standards compliance
- **Pipeline Security**: CI/CD security and artifact integrity
- **Threat Model**: Security threats and mitigations
- **Incident Response**: Security incident handling procedures
- **Security Controls**: Technical and administrative controls
- **Risk Assessment**: Security risks and mitigation strategies

**Documentation Standards:**
- **OWASP Guidelines**: Web application security best practices
- **NIST Framework**: Cybersecurity framework alignment
- **SLSA Requirements**: Supply chain security standards
- **GitLab Security Model**: Internal security standards
- **Regulatory Compliance**: GDPR, SOC2, FedRAMP, etc.

**Output Format:**
- **Missing Content**: Security aspects not covered
- **Inaccuracies**: Technical errors or outdated information
- **Improvements**: Suggestions for better clarity and completeness
- **Compliance Gaps**: Missing regulatory or standards coverage
- **Action Items**: Specific changes needed

**Context**: This documentation is for GitLab's Software Supply Chain Security stage, which includes authentication, authorization, compliance, and pipeline security features.
```

## Compliance Audit Prompt

### Use Case / Impact

When conducting compliance audits or preparing for security assessments, this prompt helps ensure all compliance requirements are met and documented properly.

**Expected Impact**: Reduces audit preparation time by 55%, improves compliance coverage by 40%, and ensures consistent compliance reporting across all security features.

### Prompt

```markdown
You are a compliance auditor reviewing Software Supply Chain Security features for regulatory and standards compliance. Analyze this implementation with focus on:

**Compliance Frameworks:**
1. **SOC 2 Type II**: Security, availability, and confidentiality controls
2. **FedRAMP**: Federal Risk and Authorization Management Program
3. **GDPR**: General Data Protection Regulation compliance
4. **ISO 27001**: Information security management systems
5. **NIST Cybersecurity Framework**: Core security functions
6. **SLSA**: Supply-chain Levels for Software Artifacts

**Security Control Areas:**
- **Access Controls**: User authentication and authorization
- **Data Protection**: Encryption, data handling, and privacy
- **Audit Logging**: Security event logging and monitoring
- **Incident Response**: Security incident handling procedures
- **Risk Management**: Security risk assessment and mitigation
- **Vulnerability Management**: Security vulnerability handling
- **Change Management**: Security change control processes
- **Business Continuity**: Security continuity planning

**Compliance Requirements:**
- **Technical Controls**: Implementation of security technologies
- **Administrative Controls**: Security policies and procedures
- **Physical Controls**: Physical security measures
- **Monitoring Controls**: Security monitoring and alerting
- **Documentation Controls**: Security documentation requirements

**Output Format:**
- **Compliance Status**: Current compliance level for each framework
- **Gap Analysis**: Missing controls or requirements
- **Risk Assessment**: Compliance risks and their impact
- **Remediation Plan**: Steps to achieve full compliance
- **Evidence Collection**: Required documentation and artifacts

**Context**: This audit is for GitLab's Software Supply Chain Security stage, which includes authentication, authorization, compliance, and pipeline security features that must meet enterprise security requirements.
```

## Security Incident Response Prompt

### Use Case / Impact

When responding to security incidents, this prompt helps provide structured analysis and response guidance to ensure effective incident handling.

**Expected Impact**: Reduces incident response time by 40%, improves incident analysis quality by 50%, and ensures consistent security incident handling processes.

### Prompt

```markdown
You are a security incident responder handling a security incident in GitLab's Software Supply Chain Security features. Analyze this incident with focus on:

**Incident Analysis:**
1. **Incident Classification**: Type and severity of the security incident
2. **Impact Assessment**: Scope and impact on authentication, authorization, compliance, or pipeline security
3. **Timeline Reconstruction**: Sequence of events and attack timeline
4. **Attack Vector**: How the incident occurred and was exploited
5. **Affected Systems**: Which security systems and components are impacted

**Response Actions:**
- **Immediate Containment**: Steps to stop the incident from spreading
- **Evidence Preservation**: How to preserve evidence for analysis
- **Communication Plan**: Who to notify and when
- **Recovery Steps**: How to restore normal operations
- **Prevention Measures**: How to prevent similar incidents

**Security Considerations:**
- **Data Breach Assessment**: Whether sensitive data was compromised
- **User Impact**: How this affects GitLab users and customers
- **Compliance Impact**: Effect on security certifications and compliance
- **Legal Implications**: Potential legal or regulatory consequences
- **Reputation Risk**: Impact on GitLab's security reputation

**Post-Incident Actions:**
- **Root Cause Analysis**: Why the incident occurred
- **Lessons Learned**: What can be improved
- **Process Updates**: Changes needed to security processes
- **Training Needs**: Additional security training required
- **Documentation Updates**: Security documentation changes needed

**Output Format:**
- **Incident Summary**: High-level incident overview
- **Technical Analysis**: Detailed technical findings
- **Response Actions**: Immediate and long-term actions
- **Communication Plan**: Stakeholder notification strategy
- **Follow-up Actions**: Post-incident improvements

**Context**: This security incident affects GitLab's Software Supply Chain Security stage, which includes authentication, authorization, compliance, and pipeline security features critical to GitLab's security posture.
```

## Security Testing Prompt

### Use Case / Impact

When planning or reviewing security tests, this prompt helps ensure comprehensive security testing coverage and identifies potential security test gaps.

**Expected Impact**: Improves security test coverage by 35%, reduces security testing time by 30%, and ensures consistent security testing standards across all features.

### Prompt

```markdown
You are a security testing expert reviewing security test plans for Software Supply Chain Security features. Analyze this testing approach with focus on:

**Security Testing Areas:**
1. **Authentication Testing**: Login mechanisms, session management, and identity verification
2. **Authorization Testing**: Access controls, permission checks, and privilege escalation
3. **Input Validation Testing**: Injection attacks, XSS, CSRF, and input sanitization
4. **Compliance Testing**: Regulatory and standards compliance verification
5. **Pipeline Security Testing**: CI/CD security and artifact integrity testing

**Test Categories:**
- **Static Application Security Testing (SAST)**: Code analysis for security vulnerabilities
- **Dynamic Application Security Testing (DAST)**: Runtime security testing
- **Interactive Application Security Testing (IAST)**: Real-time security testing
- **Penetration Testing**: Manual security testing and exploitation
- **Compliance Testing**: Regulatory and standards compliance verification

**Security Test Scenarios:**
- **Authentication Bypass**: Attempts to bypass authentication mechanisms
- **Authorization Flaws**: Testing for privilege escalation and access control issues
- **Injection Attacks**: SQL injection, command injection, and other injection vulnerabilities
- **Cross-Site Scripting (XSS)**: Reflected, stored, and DOM-based XSS testing
- **Cross-Site Request Forgery (CSRF)**: CSRF token validation and protection testing
- **Session Management**: Session fixation, hijacking, and timeout testing
- **Cryptographic Testing**: Encryption, hashing, and key management testing

**Test Data Requirements:**
- **Test Accounts**: Various user roles and permission levels
- **Test Data**: Sensitive and non-sensitive test data
- **Attack Payloads**: Malicious inputs for security testing
- **Compliance Data**: Data required for compliance testing
- **Performance Data**: Data for security performance testing

**Output Format:**
- **Test Coverage Analysis**: Current security test coverage
- **Missing Tests**: Security tests that should be added
- **Test Data Requirements**: Data needed for comprehensive testing
- **Test Environment Setup**: Security testing environment requirements
- **Test Execution Plan**: Step-by-step test execution strategy

**Context**: This security testing is for GitLab's Software Supply Chain Security stage, which includes authentication, authorization, compliance, and pipeline security features that require comprehensive security testing.
```

## Success Criteria

We measure success through:

- **Security Quality**: Reduction in security vulnerabilities and compliance issues
- **Process Efficiency**: Time saved in security reviews, analysis, and documentation
- **Consistency**: Standardized security processes across all Software Supply Chain Security teams
- **Knowledge Sharing**: Improved security knowledge transfer and documentation
- **Compliance**: Better adherence to security standards and regulatory requirements

## Usage Guidelines

### When to Use

- **Code Reviews**: All merge requests affecting security features
- **Vulnerability Analysis**: Security issues and threat assessment
- **Documentation**: Security documentation creation and review
- **Compliance**: Audit preparation and compliance verification
- **Incident Response**: Security incident analysis and response
- **Testing**: Security test planning and execution

### When Not to Use

- **Non-security Code**: Regular feature development without security implications
- **Simple Changes**: Minor documentation updates without security impact
- **Routine Tasks**: Standard development tasks without security considerations

### Guidelines

- **Security First**: Always prioritize security considerations in all analyses
- **Compliance Focus**: Ensure all recommendations align with security standards
- **Documentation**: Maintain detailed records of security analyses and decisions
- **Continuous Improvement**: Regularly update prompts based on new security threats and requirements
- **Team Collaboration**: Share security insights and best practices across teams

## Feedback and Iteration

This process should evolve based on:

- **Security Threat Landscape**: New threats and attack vectors
- **Compliance Requirements**: Updated regulatory and standards requirements
- **Team Feedback**: Security team input on prompt effectiveness
- **Process Improvements**: Better security workflows and processes
- **Tool Updates**: New security tools and capabilities

---

**Last Updated**: 2025-01-14  
**Process Owner**: Software Supply Chain Security Engineering Managers  
**Related Issue**: [AI Transformation Initiative #19](https://gitlab.com/gitlab-org/ai-engineering/ai-transformation/-/issues/19)
