import pytest

from pycfmodel import parse
from pycfmodel.action_expander import _expand_action, _expand_actions
from pycfmodel.cloudformation_actions import CLOUDFORMATION_ACTIONS


@pytest.mark.parametrize(
    "action, expected_output",
    [
        ("ec2:RunInstances", ["ec2:RunInstances"]),
        ("ec2:Run?nstances", ["ec2:RunInstances"]),
        ("ec?:RunInstances", ["ec2:RunInstances"]),
        ("ec2:Run*", ["ec2:RunInstances", "ec2:RunScheduledInstances"]),
    ],
)
def test_expand_action(action, expected_output):
    assert _expand_action(action) == expected_output


@pytest.mark.parametrize(
    "action, expected_output",
    [
        ("ec2:RunInstances", ["ec2:RunInstances"]),
        ("ec2:Run?nstances", ["ec2:RunInstances"]),
        ("ec?:RunInstances", ["ec2:RunInstances"]),
        ("ec2:Run*", ["ec2:RunInstances", "ec2:RunScheduledInstances"]),
        (["ec2:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run?nstances"], ["ec2:RunInstances"]),
        (["ec?:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run*"], ["ec2:RunInstances", "ec2:RunScheduledInstances"]),
        (["ec2:RunInstances", "ec2:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run?nstances", "ec2:Run?nstances"], ["ec2:RunInstances"]),
        (["ec?:RunInstances", "ec?:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run*", "ec2:Run*"], ["ec2:RunInstances", "ec2:RunScheduledInstances"]),
        (["*"], CLOUDFORMATION_ACTIONS),
        (["ec2:Run*", "*"], CLOUDFORMATION_ACTIONS),
    ],
)
def test_expand_actions(action, expected_output):
    assert _expand_actions(action) == expected_output


@pytest.mark.parametrize(
    "action, reverse_expected_output",
    [
        ("ec2:RunInstances", ["ec2:RunInstances"]),
        ("ec2:Run?nstances", ["ec2:RunInstances"]),
        ("ec?:RunInstances", ["ec2:RunInstances"]),
        ("ec2:Run*", ["ec2:RunInstances", "ec2:RunScheduledInstances"]),
        (["ec2:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run?nstances"], ["ec2:RunInstances"]),
        (["ec?:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run*"], ["ec2:RunInstances", "ec2:RunScheduledInstances"]),
        (["ec2:RunInstances", "ec2:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run?nstances", "ec2:Run?nstances"], ["ec2:RunInstances"]),
        (["ec?:RunInstances", "ec?:RunInstances"], ["ec2:RunInstances"]),
        (["ec2:Run*", "ec2:Run*"], ["ec2:RunInstances", "ec2:RunScheduledInstances"]),
        (["*"], CLOUDFORMATION_ACTIONS),
        (["ec2:Run*", "*"], CLOUDFORMATION_ACTIONS),
    ],
)
def test_expand_not_actions(action, reverse_expected_output):
    expected_output = sorted(set(CLOUDFORMATION_ACTIONS) - set(reverse_expected_output))
    assert _expand_actions(action, not_action=True) == expected_output


def test_expand_actions_scenario_1():
    template = {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Parameters": {"StarParameter": {"Type": "String", "Default": "*", "Description": "Star Param"}},
        "Resources": {
            "rootRole": {
                "Type": "AWS::IAM::Role",
                "Properties": {
                    "AssumeRolePolicyDocument": {
                        "Version": "2012-10-17",
                        "Statement": [
                            {
                                "Effect": "Allow",
                                "Principal": {"AWS": {"Fn::Sub": "arn:aws:iam::${AWS::AccountId}:root"}},
                                "Action": ["sts:AssumeRole"],
                            }
                        ],
                    },
                    "Path": "/",
                    "Policies": [
                        {
                            "PolicyName": "root",
                            "PolicyDocument": {
                                "Version": "2012-10-17",
                                "Statement": [
                                    {
                                        "Effect": "Allow",
                                        "Action": {"Ref": "StarParameter"},
                                        "Resource": {"Ref": "StarParameter"},
                                    }
                                ],
                            },
                        }
                    ],
                },
            }
        },
    }

    model = parse(template).resolve(extra_params={"AWS::AccountId": "123"}).expand_actions()
    assert (
        model.Resources["rootRole"].Properties.Policies[0].PolicyDocument.Statement[0].Action == CLOUDFORMATION_ACTIONS
    )


def test_resolve_scenario_2():
    template = {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Description": "IAM role for Lambda",
        "Parameters": {"LambdaFunctionName": {"Description": "Name of the lambda function", "Type": "String"}},
        "Resources": {
            "lambdaRole": {
                "Properties": {
                    "AssumeRolePolicyDocument": {
                        "Statement": [
                            {
                                "Action": "sts:AssumeRole",
                                "Effect": "Allow",
                                "Principal": {"Service": ["lambda.amazonaws.com"]},
                            }
                        ],
                        "Version": "2012-10-17",
                    },
                    "Path": "/",
                    "Policies": [
                        {
                            "PolicyDocument": {
                                "Statement": [
                                    {
                                        "Action": ["lambda:*"],
                                        "Effect": "Allow",
                                        "Resource": [
                                            {
                                                "Fn::Sub": (
                                                    "arn:aws:lambda:*:${AWS::AccountId}:function:${LambdaFunctionName}"
                                                )
                                            }
                                        ],
                                    }
                                ],
                                "Version": "2012-10-17",
                            },
                            "PolicyName": "lambda_permissions",
                        },
                        {
                            "PolicyDocument": {
                                "Statement": [
                                    {
                                        "Action": ["xray:PutTraceSegments", "xray:PutTelemetryRecords"],
                                        "Effect": "Allow",
                                        "Resource": ["*"],
                                    }
                                ],
                                "Version": "2012-10-17",
                            },
                            "PolicyName": "AWSXrayWriteOnlyAccess",
                        },
                        {
                            "PolicyDocument": {
                                "Statement": [
                                    {
                                        "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
                                        "Effect": "Allow",
                                        "Resource": ["*"],
                                    }
                                ],
                                "Version": "2012-10-17",
                            },
                            "PolicyName": "Logging",
                        },
                    ],
                    "RoleName": {"Fn::Sub": "${LambdaFunctionName}-role"},
                },
                "Type": "AWS::IAM::Role",
            }
        },
    }
    model = (
        parse(template)
        .resolve(extra_params={"AWS::AccountId": "123", "LambdaFunctionName": "test-lambda"})
        .expand_actions()
    )
    assert model.Resources["lambdaRole"].Properties.AssumeRolePolicyDocument.Statement[0].Action == ["sts:AssumeRole"]

    assert model.Resources["lambdaRole"].Properties.Policies[0].PolicyDocument.Statement[0].Action == [
        "lambda:AddLayerVersionPermission",
        "lambda:AddPermission",
        "lambda:AssociateRuntimeAlias",
        "lambda:AssociateRuntimeVersion",
        "lambda:CancelDurableExecutionJob",
        "lambda:CheckpointDurableExecution",
        "lambda:ConnectMicrovm",
        "lambda:CreateAlias",
        "lambda:CreateCapacityProvider",
        "lambda:CreateCodeSigningConfig",
        "lambda:CreateEventSourceMapping",
        "lambda:CreateFunction",
        "lambda:CreateFunctionUrlConfig",
        "lambda:CreateLayer",
        "lambda:CreateMicrovmAuthToken",
        "lambda:CreateMicrovmImage",
        "lambda:CreateMicrovmShellAuthToken",
        "lambda:CreateNetworkConnector",
        "lambda:CreateRuntime",
        "lambda:CreateRuntimeAlias",
        "lambda:CreateRuntimeVersion",
        "lambda:CreateWebFunction",
        "lambda:CreateWebFunctionEndpoint",
        "lambda:CreateWebFunctionRevision",
        "lambda:DeleteAlias",
        "lambda:DeleteCapacityProvider",
        "lambda:DeleteCodeSigningConfig",
        "lambda:DeleteDurableExecution",
        "lambda:DeleteEventSourceMapping",
        "lambda:DeleteFunction",
        "lambda:DeleteFunctionCodeSigningConfig",
        "lambda:DeleteFunctionConcurrency",
        "lambda:DeleteFunctionEventInvokeConfig",
        "lambda:DeleteFunctionUrlConfig",
        "lambda:DeleteLayer",
        "lambda:DeleteLayerVersion",
        "lambda:DeleteMicrovmImage",
        "lambda:DeleteMicrovmImageVersion",
        "lambda:DeleteNetworkConnector",
        "lambda:DeleteProvisionedConcurrencyConfig",
        "lambda:DeleteResourcePolicy",
        "lambda:DeleteRuntime",
        "lambda:DeleteRuntimeAlias",
        "lambda:DeleteRuntimeVersion",
        "lambda:DeleteWebFunction",
        "lambda:DeleteWebFunctionEndpoint",
        "lambda:DeleteWebFunctionRevision",
        "lambda:DisableReplication",
        "lambda:EnableReplication",
        "lambda:GetAccountSettings",
        "lambda:GetAlias",
        "lambda:GetCapacityProvider",
        "lambda:GetCodeSigningConfig",
        "lambda:GetDurableExecution",
        "lambda:GetDurableExecutionHistory",
        "lambda:GetDurableExecutionJob",
        "lambda:GetDurableExecutionState",
        "lambda:GetEventSourceMapping",
        "lambda:GetFunction",
        "lambda:GetFunctionCodeSigningConfig",
        "lambda:GetFunctionConcurrency",
        "lambda:GetFunctionConfiguration",
        "lambda:GetFunctionEventInvokeConfig",
        "lambda:GetFunctionRecursionConfig",
        "lambda:GetFunctionScalingConfig",
        "lambda:GetFunctionUrlConfig",
        "lambda:GetLayer",
        "lambda:GetLayerVersion",
        "lambda:GetLayerVersionPolicy",
        "lambda:GetMicrovm",
        "lambda:GetMicrovmImage",
        "lambda:GetMicrovmImageBuild",
        "lambda:GetMicrovmImageVersion",
        "lambda:GetNetworkConnector",
        "lambda:GetPolicy",
        "lambda:GetProvisionedConcurrencyConfig",
        "lambda:GetResourcePolicy",
        "lambda:GetRuntime",
        "lambda:GetRuntimeAlias",
        "lambda:GetRuntimeManagementConfig",
        "lambda:GetRuntimeVersion",
        "lambda:GetWebAccountSettings",
        "lambda:GetWebFunction",
        "lambda:GetWebFunctionEndpoint",
        "lambda:GetWebFunctionRevision",
        "lambda:InvokeAsync",
        "lambda:InvokeFunction",
        "lambda:InvokeFunctionUrl",
        "lambda:InvokeWebFunctionEndpoint",
        "lambda:ListAliases",
        "lambda:ListCapacityProviders",
        "lambda:ListCodeSigningConfigs",
        "lambda:ListDurableExecutionJobs",
        "lambda:ListDurableExecutionsByFunction",
        "lambda:ListEventSourceMappings",
        "lambda:ListFunctionEventInvokeConfigs",
        "lambda:ListFunctionUrlConfigs",
        "lambda:ListFunctionVersionsByCapacityProvider",
        "lambda:ListFunctions",
        "lambda:ListFunctionsByCodeSigningConfig",
        "lambda:ListLayerVersions",
        "lambda:ListLayers",
        "lambda:ListManagedMicrovmImageVersions",
        "lambda:ListManagedMicrovmImages",
        "lambda:ListMicrovmImageBuilds",
        "lambda:ListMicrovmImageVersions",
        "lambda:ListMicrovmImages",
        "lambda:ListMicrovms",
        "lambda:ListNetworkConnectorVersions",
        "lambda:ListNetworkConnectors",
        "lambda:ListProvisionedConcurrencyConfigs",
        "lambda:ListRuntimeAliases",
        "lambda:ListRuntimeVersions",
        "lambda:ListRuntimes",
        "lambda:ListTags",
        "lambda:ListVersionsByFunction",
        "lambda:ListWebFunctionEndpoints",
        "lambda:ListWebFunctionRevisions",
        "lambda:ListWebFunctions",
        "lambda:PassCapacityProvider",
        "lambda:PassNetworkConnector",
        "lambda:PauseDurableExecution",
        "lambda:PublishLayerVersion",
        "lambda:PublishVersion",
        "lambda:PutFunctionCodeSigningConfig",
        "lambda:PutFunctionConcurrency",
        "lambda:PutFunctionEventInvokeConfig",
        "lambda:PutFunctionRecursionConfig",
        "lambda:PutFunctionScalingConfig",
        "lambda:PutProvisionedConcurrencyConfig",
        "lambda:PutResourcePolicy",
        "lambda:PutRuntimeManagementConfig",
        "lambda:RemoveLayerVersionPermission",
        "lambda:RemovePermission",
        "lambda:RestoreRuntime",
        "lambda:ResumeDurableExecution",
        "lambda:ResumeMicrovm",
        "lambda:RunMicrovm",
        "lambda:SendDurableExecutionCallbackFailure",
        "lambda:SendDurableExecutionCallbackHeartbeat",
        "lambda:SendDurableExecutionCallbackSuccess",
        "lambda:StopDurableExecution",
        "lambda:StopDurableExecutionsByFunction",
        "lambda:SuspendMicrovm",
        "lambda:TagResource",
        "lambda:TerminateMicrovm",
        "lambda:UntagResource",
        "lambda:UpdateAlias",
        "lambda:UpdateCapacityProvider",
        "lambda:UpdateCodeSigningConfig",
        "lambda:UpdateEventSourceMapping",
        "lambda:UpdateFunctionCode",
        "lambda:UpdateFunctionCodeSigningConfig",
        "lambda:UpdateFunctionConfiguration",
        "lambda:UpdateFunctionEventInvokeConfig",
        "lambda:UpdateFunctionUrlConfig",
        "lambda:UpdateLayer",
        "lambda:UpdateMicrovmImage",
        "lambda:UpdateMicrovmImageVersion",
        "lambda:UpdateNetworkConnector",
        "lambda:UpdateRuntime",
        "lambda:UpdateRuntimeAlias",
        "lambda:UpdateRuntimeVersion",
        "lambda:UpdateWebFunctionEndpoint",
    ]
    assert model.Resources["lambdaRole"].Properties.Policies[1].PolicyDocument.Statement[0].Action == [
        "xray:PutTelemetryRecords",
        "xray:PutTraceSegments",
    ]
    assert model.Resources["lambdaRole"].Properties.Policies[2].PolicyDocument.Statement[0].Action == [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
    ]
